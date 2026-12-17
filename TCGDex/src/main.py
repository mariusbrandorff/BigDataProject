from argparse import ArgumentParser
import asyncio
from tcgdexHandler import TCGDexHandler
from kafka_watch import main as kafkamain, parse as kafkaparse
from regular import job_get_tracked_cards, main as cronmain
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from hiveController import create_tables
# Don't touch, I will do this :)

async def main():
    # parser = ArgumentParser()
    # parser.add_argument("-b", "--bootstrap-server", type=str, default="localhost:9092")

    # kafkaparse(parser)


    # args = parser.parse_args()
    # # Run a listener for kafka
    # await kafkamain(args.in_topic, args.out_topic, args.bootstrap_server)
    # # Run a cron job worker
    # await cronmain()
    create_tables()
    
    # TODO: This is only done for testing purposes, should be implemented properly
    handler = TCGDexHandler(in_topic="new_card", out_topic="tcg", bootstrap_servers="localhost:9092")
    handler.start()
    scheduler = BlockingScheduler()
    scheduler.add_job(job_get_tracked_cards, CronTrigger.from_crontab("*/1 * * * *"), args=[handler])
    scheduler.start()

if __name__ == "__main__":
    asyncio.run(main())