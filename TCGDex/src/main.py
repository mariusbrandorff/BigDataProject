from argparse import ArgumentParser
import asyncio
from tcgdexHandler import TCGDexHandler
from kafka_watch import main as kafkamain, parse as kafkaparse
from regular import job_get_tracked_cards, main as cronmain
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from hiveController import create_tables
from envdefault import EnvDefault


async def main():
    parser = ArgumentParser()
    parser.add_argument(
        "-b",
        "--bootstrap-server",
        dest="bootstrap_server",
        action=EnvDefault,
        envvar="BOOTSTRAP_SERVER",
        help="Specify the bootstrap server for kafka (can also be specified using BOOTSTRAP_SERVER environment variable)"
    )
    parser.add_argument(
        "-H",
        "--hive-host",
        dest="hive_host",
        action=EnvDefault,
        envvar="HIVE_HOST",
        help="Specify the host for hive (can also be specified using HIVE_HOST environment variable)"
    )
    
    parser.add_argument(
        "-i",
        "--in",
        dest="in_topic",
        action=EnvDefault,
        envvar="IN_TOPIC",
        help="Specify the in topic to process (can also be specified using IN_TOPIC environment variable)",
    )
    
    parser.add_argument(
        "-o",
        "--out",
        dest="out_topic",
        action=EnvDefault,
        envvar="OUT_TOPIC",
        help="Specify the out topic to process (can also be specified using OUT_TOPIC environment variable)",
    )
    

    create_tables()
    
    # TODO: This is only done for testing purposes, should be implemented properly
    args = parser.parse_args()
    handler = TCGDexHandler(in_topic=args.in_topic, out_topic=args.out_topic, bootstrap_servers=args.bootstrap_server)
    handler.start()
    scheduler = BlockingScheduler()
    scheduler.add_job(job_get_tracked_cards, CronTrigger.from_crontab("*/1 * * * *"), args=[handler])
    scheduler.start()

if __name__ == "__main__":
    asyncio.run(main())