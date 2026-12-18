import os

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from tcgdexHandler import TCGDexHandler


def job_update_tracked_cards(handler: TCGDexHandler):
    handler.load_cards()
    print(f"Cronjob processing {len(handler.cards)} cards")
    for card in handler.cards:
        handler.process_card(card)

def main(handler: TCGDexHandler, instant: bool = False):
    print("Starting cronjob")
    if instant:
        job_update_tracked_cards(handler)
        return
    
    cron_expr = os.environ["SCHEDULE"]  # e.g. "*/5 * * * *"

    scheduler = BlockingScheduler()
    trigger = CronTrigger.from_crontab(cron_expr)
    scheduler.add_job(job_update_tracked_cards, trigger, [handler,])
    scheduler.start()


# Doesn't work
# if __name__ == "__main__":
#     main(instant=True)
    
