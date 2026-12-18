import os

from pyhive import hive
from datetime import datetime

hivehost = os.environ.get("HIVE_HOST") or "localhost:10000"

connection = hive.Connection(
        host=hivehost.split(":")[0],
        port=hivehost.split(":")[1],
        username="hive",
        database="default"
    )
    
cursor = connection.cursor()

def create_tables():
    
    # Pokemon cards table
    # cursor.execute("""
    #                 CREATE TABLE IF NOT EXISTS pokemonCards
    #                 ROW FORMAT SERDE
    #                     'org.apache.hadoop.hive.serde2.avro.AvroSerDe'
    #                 STORED AS INPUTFORMAT
    #                     'org.apache.hadoop.hive.ql.io.avro.AvroContainerInputFormat'
    #                 OUTPUTFORMAT
    #                     'org.apache.hadoop.hive.ql.io.avro.AvroContainerOutputFormat'
    #                 TBLPROPERTIES (
    #                     'avro.schema.url'='file:///tmp/pokemonSchema.avsc'
    #                 )
    #     """)
    # Tracked cards table        
    cursor.execute("""
            CREATE TABLE IF NOT EXISTS trackedCards(
                id STRING
            )
    """)

    print("Tables created successfully.")

def insert_into_tracked_cards(id: str):
    cursor.execute(f"""
        INSERT INTO trackedCards (id) VALUES ('{id}')
    """)

    # Commit the transaction to save changes
    connection.commit()

    # call job to update 


def get_tracked_cards_hdfs():
    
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