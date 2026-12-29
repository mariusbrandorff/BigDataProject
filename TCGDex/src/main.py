from argparse import ArgumentParser
import asyncio
from concurrent.futures import ThreadPoolExecutor, wait
from tcgdexHandler import TCGDexHandler
from regular import main as cron_main
from kafka_watch import main as kafka_main
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from envdefault import EnvDefault


def main():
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
    
    parser.add_argument(
        "-s",
        "--schedule",
        action=EnvDefault,
        envvar="SCHEDULE",
        default="*/5 * * * *"
    )

    # TODO: This is only done for testing purposes, should be implemented properly
    args = parser.parse_args()

    print(f"Starting with: In: '{args.in_topic}', Out: '{args.out_topic}', Bootstrap: '{args.bootstrap_server}', Hive: '{args.hive_host}', Schedule: '{args.schedule}")
    handler = TCGDexHandler(args.in_topic, args.out_topic, args.bootstrap_server, args.hive_host)

    with ThreadPoolExecutor(2) as pool:
        futures = [
            pool.submit(cron_main, handler),
            pool.submit(kafka_main, handler)
        ]
        while wait(futures, timeout=0.5).not_done:  # stay responsive to signals
            pass
    
    for future in futures:
        future.result()

if __name__ == "__main__":
    main()