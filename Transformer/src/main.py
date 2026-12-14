from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor, wait
import logging
import os
import signal
from threading import Event, Thread

from logger import setup_logging
from envdefault import EnvDefault
from biquote import BiquoteTransformer
from openskin import OpenSkinTransformer
from tcgdex import TCGDexTransformer

topic_format = "{TOPIC}_out"
setup_logging(logging.WARN)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def main():
    parser = ArgumentParser()

    topics = [
        "biquote",
        "openskin",
        "tcgdex"
    ]

    for topic in topics:
        parser.add_argument(
            f"-{topic[0]}",
            f"--{topic}-topic",
            dest=f"{topic}_topic",
            action=EnvDefault,
            envvar=f"{topic.upper()}_TOPIC",
            help=f"Specify the topic for {topic} (can also be specified using {topic.upper()}_TOPIC environment variable)",
            default=topic_format.replace("{TOPIC}", topic)
        )

    parser.add_argument(
        "--bootstrap-servers",
        dest="bootstrap_servers",
        action=EnvDefault,
        envvar="BOOTSTRAP_SERVERS",
        help="Specify the hostname for kafkas bootstrap servers (can also be specified using BOOTSTRAP_SERVERS environment variable)"
    )

    parser.add_argument(
        "--hdfs-host",
        dest="hdfs_host",
        action=EnvDefault,
        envvar="HDFS_HOST",
        help="Specify the hostname for hdfs (can also be specified using HDFS_HOST environment variable)"
    )
    
    args = parser.parse_args()

    biquote = BiquoteTransformer(args.biquote_topic, args.bootstrap_servers, args.hdfs_host)
    open_skin = OpenSkinTransformer(args.openskin_topic, args.bootstrap_servers, args.hdfs_host)
    tcg_dex = TCGDexTransformer(args.tcgdex_topic, args.bootstrap_servers, args.hdfs_host)


    stop = Event()
    signal_count = 0

    def request_stop(signum, frame):
        nonlocal signal_count
        signal_count += 1
        if signal_count > 1:  # second Ctrl+C: quit right now
            os._exit(128 + signum)
        stop.set()

    signal.signal(signal.SIGINT, request_stop)   # Ctrl+C
    signal.signal(signal.SIGTERM, request_stop)  # docker stop, systemd, kill

    def run_transformer(transformer):
        try:
            transformer.run(stop)
        except Exception:
            logger.exception(f"{transformer.topic_name} crashed, stopping the others")
            stop.set()
            raise

    with ThreadPoolExecutor(3) as pool:
        futures = [pool.submit(run_transformer, t) for t in (biquote, open_skin, tcg_dex)]
        while wait(futures, timeout=0.5).not_done:  # stay responsive to signals
            pass

    for future in futures:
        future.result()


if __name__ == "__main__":
    main()