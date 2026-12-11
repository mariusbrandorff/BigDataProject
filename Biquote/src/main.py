from argparse import ArgumentParser
import asyncio
import logging

from logger import setup_logging
from biquotehandler import BiquoteHandler
from envdefault import EnvDefault

# Don't touch, I will do this :)
setup_logging(logging.INFO)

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

    args = parser.parse_args()
    logging.info(f"Starting handler with In: {args.in_topic}, Out: {args.out_topic}, Bootstrap: {args.bootstrap_server}, Hive: {args.hive_host}")
    handler = BiquoteHandler(args.in_topic, args.out_topic, args.bootstrap_server, args.hive_host)

    await handler.start()
    while handler.is_running:
        await asyncio.sleep(10)  # Timeout argument?


if __name__ == "__main__":
    asyncio.run(main())
