import argparse
import asyncio
from datetime import datetime, timedelta
import os
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import insert

from envdefault import EnvDefault
from shared.models import AnalyticsEvent


async def job(ns: argparse.Namespace):
    hive_engine = create_engine(f"hive://{ns.hive_host}/analytics")
    cache_engine = create_engine(f"postgresql+psycopg2://postgres:postgres@{ns.cache_host}/analytics")
    
    cache_factory = sessionmaker(bind=cache_engine)
    hive_factory = sessionmaker(bind=hive_engine)
    
    # make argument for cutoff duration
    cutoff = datetime.now() - timedelta(days=100)
    
    # batch data load
    batch_size = 1000
    # how much is loaded
    total_loaded = 0

    with hive_factory() as hive_session, cache_factory() as cache_session:
        query = select(AnalyticsEvent).where(AnalyticsEvent.timestamp >= cutoff)
        if ns.assets:
            query = query.where(AnalyticsEvent.id.in_(ns.assets))
        query = query.order_by(AnalyticsEvent.timestamp)

        results = hive_session.execute(query).scalars().yield_per(batch_size)
        
        batch = []
        
        for event in results:
            # mapping in case python is a bitch
            batch.append({
                "id": event.id,
                "timestamp": event.timestamp,
                "bid": event.bid,
                "high": event.high,
                "low": event.low,
                "topic": event.topic,
                "source": event.source,
                "dt": event.dt,       
            })
            
            if len(batch) >= batch_size:
                statement = insert(AnalyticsEvent).values(batch)
                statement = statement.on_conflict_do_nothing(index_elements=['id'])
               
                try:
                    result = cache_session.execute(statement)
                    cache_session.commit()
                    total_loaded += result.rowcount
                except Exception:
                    cache_session.rollback()
                    print("Error occurred while inserting batch into cache. Rolling back.")
                
                print(f"Loaded {total_loaded} events into cache.")
                batch.clear()
                
        if batch:
            statement = insert(AnalyticsEvent).values(batch)
            statement = statement.on_conflict_do_nothing(index_elements=['id'])
            try:
                result = cache_session.execute(statement)
                cache_session.commit()
                total_loaded += result.rowcount
            except Exception:
                cache_session.rollback()
                print("Error occurred while inserting final batch into cache. Rolling back.")
            
            print(f"Loaded {total_loaded} events into cache.")

async def main(instant: bool = False):
    parser = argparse.ArgumentParser(description="Run the job on a schedule.")
    parser.add_argument(
        "--schedule",
        action=EnvDefault,
        envvar="SCHEDULE",
        type=str,
        help="Cron expression for scheduling the job.",
        default="*/5 * * * *"  # Default to every 5 minutes
    )
    parser.add_argument(
        "--hive-host",
        action=EnvDefault,
        envvar="HIVE_HOST",
        type=str,
        help="Hive host for the job.",
    )
    parser.add_argument(
        "--cache-host",
        action=EnvDefault,
        envvar="CACHE_HOST",
        type=str,
        help="Cache host for the job.",
    )
    parser.add_argument(
        "--assets",
        type=lambda value: [asset.strip() for asset in value.split(",") if asset.strip()],
        default=[],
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

