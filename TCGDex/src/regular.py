import asyncio
from datetime import datetime
import os


from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from pyhive import hive
from TCGDex.src.hiveController import insert_into_tracked_cards, get_tracked_cards_hdfs
from tcgdexHandler import TCGDexHandler

connection = hive.Connection(
        host="localhost",
        port=10000,
        username="hive",
        database="default"
    )
    
cursor = connection.cursor()
# Chron jobbet skal først 
# Hente kort som skal trackes fra hive, Fetch pris for kort og læg op i hdfs, Lig nye kort op i hdfs. køre efter cron schedule (hvert 5 minut)
def job_get_tracked_cards(handler: object = TCGDexHandler):
    
    cards = get_tracked_cards_hdfs() #Get new cards from kafka and add to trackedCards table in hive

    for card in cards:
        handler.populate_tracked_cards(card.id)
        print("card: "+card.name)

    cursor.execute("""
        SELECT * FROM trackedCards
    """)
    print(cursor.fetchall())

def job_update_tracked_cards(handler: object = TCGDexHandler):        
    cards = handler.get_tracked_cards()
    for card in cards:
        handler.serialize(card.id)
        print("card: "+card.name + "price updated to: "+str(card.price))

async def main(instant: bool = False): 
    if instant:
        job_update_tracked_cards()
        return
    
    cron_expr = os.environ["SCHEDULE"]  # e.g. "*/5 * * * *"

    scheduler = BlockingScheduler()
    trigger = CronTrigger.from_crontab(cron_expr)
    scheduler.add_job(job_update_tracked_cards, trigger=trigger)
    scheduler.start()


if __name__ == "__main__":
    asyncio.run(main(True))
    
