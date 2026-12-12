import asyncio
from datetime import datetime
import os


from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from pyhive import hive
from OpenSkin.src.hiveController import insert_into_tracked_skins, get_tracked_skins_hdfs
from openskinhandler import OpenSkinHandler

connection = hive.Connection(
        host="localhost",
        port=8001, # Is this the right port??
        username="hive",
        database="default"
    )

cursor = connection.cursor()

def job_get_tracked_skins(handler: object = OpenSkinHandler):
    skins = get_tracked_skins_hdfs()

    for skin in skins:
        handler.populate_tracked_skins(skin)
        print(f"Skin: {skin.name}")

    cursor.execute("""
        SELECT * FROM trackedSkins
    """)
    print(cursor.fetchall())

def job_update_tracked_skins(handler: object = OpenSkinHandler):
    skins = handler.get_tracked_skins()
    
    for skin in skins:
        handler.serialize(skin) #Serialize a skin to Avro format 
        print(f"Skin: {skin.name} price updated to: {skin.price}")

async def main(instant: bool = False):
    if instant:
        job_get_tracked_skins()
        return

    cron_expr = os.environ["SCHEDULE"]

    scheduler = BlockingScheduler()
    trigger = CronTrigger.from_crontab(cron_expr)
    scheduler.add_job(job_update_tracked_skins, trigger=trigger)
    scheduler.strat()

if __name__ == "__main__":
    asyncio.run(main(True))