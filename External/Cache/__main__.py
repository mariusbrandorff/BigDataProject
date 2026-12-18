import argparse
import asyncio
from contextlib import ExitStack, contextmanager
from datetime import date, datetime, timedelta
import logging
import os
from typing import Any, Generator
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import ScalarResult, create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.dialects.postgresql import distinct_on, insert

from src.logger import setup_logging
from src.envdefault import EnvDefault
from src.shared.models.hive import AnalyticsEvent as HiveAnalyticsEvent
from src.shared.models.cache import AnalyticsEvent as CacheAnalyticsEvent, Identifier

setup_logging(logging.INFO)
LOGGER = logging.getLogger(__name__)


# region Functions
@contextmanager
def get_sessions(
    hive_host: str, cache_connection_string: str
) -> Generator[tuple[Session, Session], Any, None]:
    hive_engine = create_engine(f"hive://{hive_host}/analytics")
    cache_engine = create_engine(cache_connection_string)

    cache_factory = sessionmaker(bind=cache_engine)
    hive_factory = sessionmaker(bind=hive_engine)
    with ExitStack() as stack:
        hive_session = stack.enter_context(hive_factory())
        cache_session = stack.enter_context(cache_factory())
        yield hive_session, cache_session


def get_identifiers(hive_session: Session, cache_session: Session) -> dict[str, int]:
    """
    Get all identifiers from the cache and return a mapping of identifier to id.
    If an identifier is not in the cache, insert it and add it to the mapping.
    """
    identifiers: dict[str, int] = {}

    cache_query = select(Identifier.id, Identifier.identifier)
    cache_results = cache_session.execute(cache_query).all()
    LOGGER.info(f"Found {len(cache_results)} identifiers in cache.")
    for id, identifier in cache_results:
        identifiers[identifier] = id

    hive_query = select(HiveAnalyticsEvent.id, HiveAnalyticsEvent.topic).ext(distinct_on(HiveAnalyticsEvent.id))
    hive_results = hive_session.execute(hive_query).all()
    LOGGER.info(f"Found {len(hive_results)} identifiers in hive.")

    identifiers_added: list[Identifier] = []
    for identifier in hive_results:
        if identifier[0] not in identifiers:
            new_identifier = Identifier(identifier=identifier[0], topic=identifier[1])
            cache_session.add(new_identifier)
            cache_session.flush()
            identifiers[identifier] = new_identifier.id
            identifiers_added.append(new_identifier)

    LOGGER.info(
        f"Added {len(identifiers_added)} identifiers:\n"
        + "\n".join([f"\t{i.id}: {i.identifier}" for i in identifiers_added])
    )

    return identifiers


def get_hive_events(
    hive_session: Session,
    cutoff: datetime,
    batch_size: int = 1000,
    assets: list[str] | None = None,
):
    """
    Get all events from the hive database that are newer than the cutoff.
    If assets is provided, filter by those assets.
    """
    query = select(
        HiveAnalyticsEvent.id,
        HiveAnalyticsEvent.timestamp,
        HiveAnalyticsEvent.bid,
        HiveAnalyticsEvent.high,
        HiveAnalyticsEvent.low,
        HiveAnalyticsEvent.topic,
        HiveAnalyticsEvent.source,
        HiveAnalyticsEvent.dt,
    ).where(HiveAnalyticsEvent.timestamp >= cutoff)
    if assets:
        LOGGER.info(f"Filtering for assets: {assets}")
        query = query.where(HiveAnalyticsEvent.id.in_(assets))
    query = query.order_by(HiveAnalyticsEvent.timestamp)

    return hive_session.execute(query).yield_per(batch_size)


def insert_batch(cache_session: Session, batch: list[dict[str, Any]]) -> int:
    LOGGER.info("Inserting!")
    statement = insert(CacheAnalyticsEvent).values(batch)
    statement = statement.on_conflict_do_nothing(constraint="uq_all_analytics_event")
    loaded = 0
    try:
        result = cache_session.execute(statement)
        cache_session.commit()
        loaded = result.rowcount  # type: ignore
    except Exception as e:
        cache_session.rollback()
        LOGGER.error("Error occurred while inserting batch into cache. Rolling back.")
        LOGGER.error(f"Error: {e}")
        LOGGER.error(e.__traceback__)
        raise e

    LOGGER.info(f"Loaded {loaded} events into cache.")

    return loaded


# endregion


# region Job
async def job(ns: argparse.Namespace):
    # make argument for cutoff duration
    cutoff = datetime.now() - timedelta(days=100)

    # batch data load
    batch_size = 100
    # how much is loaded
    total_loaded = 0

    with get_sessions(ns.hive_host, ns.cache_connection_string) as (hive_session, cache_session):
        # Get all already inserted identifiers from the cache in map<identifier, int id>
        #  -> Select distinct identifiers from hive, insert new identifiers into cache and add to map
        #  -> Go through hive events and add to cache.

        identifiers = get_identifiers(hive_session, cache_session)
        results = get_hive_events(hive_session, cutoff, batch_size, ns.assets)

        batch: list[dict[str, Any]] = []

        for event in results:
            # mapping in case python is a bitch
            batch.append(
                {
                    "identifier_id": identifiers[event.id],
                    "timestamp": event.timestamp,
                    "bid": event.bid,
                    "high": event.high,
                    "low": event.low,
                    "topic": event.topic,
                    "source": event.source,
                    "dt": date.fromisoformat(event.dt),
                }
            )

            if len(batch) >= batch_size:
                total_loaded += insert_batch(cache_session, batch)
                batch.clear()

        if batch:
            LOGGER.info(f"Inserting final batch of {len(batch)} events.")
            total_loaded += insert_batch(cache_session, batch)

        LOGGER.info(f"Loaded {total_loaded} events into cache.")


# endregion

# region Main


async def main(instant: bool = False):
    parser = argparse.ArgumentParser(description="Run the job on a schedule.")
    parser.add_argument(
        "--schedule",
        action=EnvDefault,
        envvar="SCHEDULE",
        type=str,
        help="Cron expression for scheduling the job.",
        default="*/5 * * * *",  # Default to every 5 minutes
    )
    parser.add_argument(
        "--hive-host",
        action=EnvDefault,
        envvar="HIVE_HOST",
        type=str,
        help="Hive host for the job.",
    )
    parser.add_argument(
        "--cache-connection-string",
        action=EnvDefault,
        envvar="CACHE_CONNECTION_STRING",
        type=str,
        help="Cache connection string for the job.",
    )
    parser.add_argument(
        "--assets",
        type=lambda value: [
            asset.strip() for asset in value.split(",") if asset.strip()
        ],
        default=None,
        help="Comma-separated list of assets to cache.",
    )
    args = parser.parse_args()

    if instant:
        await job(args)
        return

    scheduler = BlockingScheduler()
    trigger = CronTrigger.from_crontab(args.schedule)
    scheduler.add_job(asyncio.run, trigger, [job])
    scheduler.start()


if __name__ == "__main__":
    asyncio.run(main(True))

# endregion
