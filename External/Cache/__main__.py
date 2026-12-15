import argparse
import asyncio
import os
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from envdefault import EnvDefault
from shared.models import AnalyticsEvent


async def job(ns: argparse.Namespace):
    hive_engine = create_engine(f"hive://{ns.hive_host}/analytics")
    cache_engine = create_engine(f"postgresql+psycopg2://postgres:postgres@{ns.cache_host}/analytics")
    
    cache_factory = sessionmaker(bind=cache_engine)
    hive_factory = sessionmaker(bind=hive_engine)
    
    cache_session = cache_factory()
    
    hive_session = hive_factory()
    for instance in hive_session.query(AnalyticsEvent):
        print(instance.id)

    for abcdefg in cache_session.query(AnalyticsEvent):
        print(abcdefg.id)

    
    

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

