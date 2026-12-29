from argparse import ArgumentParser
from time import sleep

from envdefault import EnvDefault
from tcgdexHandler import TCGDexHandler

# Default needs

def parse(parser: ArgumentParser):
    parser.add_argument(
        "-i", "--in", dest="in_topic",
        action=EnvDefault, envvar='IN_TOPIC',
        help="Specify the in topic to process (can also be specified using IN_TOPIC environment variable)"
    )
    parser.add_argument(
        "-o", "--out", dest="out_topic",
        action=EnvDefault, envvar='OUT_TOPIC',
        help="Specify the out topic to process (can also be specified using OUT_TOPIC environment variable)"
    )

def main(handler: TCGDexHandler):
    handler.start()

    while handler.is_running:
        sleep(10) # 10 seconds

# ?


# Doesn't work atm
# if __name__ == "__main__":
#     parser = ArgumentParser()
#     parse(parser)

#     args = parser.parse_args()

#     main(args.in_topic, args.out_topic, "localhost:9092", "")