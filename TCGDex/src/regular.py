import asyncio
from datetime import datetime
import os


from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from pyhive import hive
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
def job(handler: object = TCGDexHandler):
    cursor.execute("""
                CREATE TABLE IF NOT EXISTS pokemonCards
                ROW FORMAT SERDE
                    'org.apache.hadoop.hive.serde2.avro.AvroSerDe'
                STORED AS INPUTFORMAT
                    'org.apache.hadoop.hive.ql.io.avro.AvroContainerInputFormat'
                OUTPUTFORMAT
                    'org.apache.hadoop.hive.ql.io.avro.AvroContainerOutputFormat'
                TBLPROPERTIES (
                    'avro.schema.url'='file:///tmp/pokemonSchema.avsc'
                )
    """)
        
    cursor.execute("""
            CREATE TABLE IF NOT EXISTS trackedCards(
                id STRING
            )
    """)
    
    #TODO: There is an error with this, fix it
    #tracked_cards = get_tracked_cards()
    
    # for card in tracked_cards:
    #     processed_card = handler.process_card(card.id) 
    #     #Upload to HDFS via pyhive
    #     upload_to_hdfs(processed_card.id, processed_card.name, processed_card.serie, processed_card.set, processed_card.observed_at, processed_card.variants, processed_card.price) #upload relevant card info to develop history in hdfs
    
    # TODO: This should be named better, as it's named the same as the method for hive
    cards = handler.get_tracked_cards() #Get new cards from kafka and add to trackedCards table in hive
    
    for card in cards: 
        print(f"New card found: {card}")
        insert_into_tracked_cards(card) #Add new cards to trackedCards table in hive
        
    cursor.execute("""
        SELECT * FROM trackedCards
    """)
    print(cursor.fetchall())

        
def insert_into_tracked_cards(id: str):
    
    cursor.execute(f"""
        INSERT INTO trackedCards (id) VALUES ('{id}')
    """)

def get_tracked_cards():
    
    cursor.execute("""
        SELECT id FROM trackedCards
    """)
    
    tracked_cards = cursor.fetchall()
    
    return tracked_cards

def upload_to_hdfs(id: str, name: str, serie: str, set: str, observed_at: datetime, variants: list, price: float):
    cursor.execute(f"""
            INSERT INTO TABLE pokemonCards 
            ('{id}', '{name}', '{serie}', '{set}', '{observed_at}', {variants}, {price})
        """)

async def main(instant: bool = False):
    
    
    if instant:
        job()
        return
    
    cron_expr = os.environ["SCHEDULE"]  # e.g. "*/5 * * * *"

    scheduler = BlockingScheduler()
    trigger = CronTrigger.from_crontab(cron_expr)
    scheduler.add_job(job, trigger=trigger)
    scheduler.start()


if __name__ == "__main__":
    asyncio.run(main(True))
    
