from pyhive import hive
from datetime import datetime

connection = hive.Connection(
        host="localhost",
        port=8001,
        username="hive",
        database="default"
    )

cursor = connection.cursor()

def create_tables():
    
    cursor.execute("""
                    CREATE TABLE IF NOT EXISTS openSkin
                    ROW FORMAT SERDE
                        'org.apache.hadoop.hive.serde2.avro.AvroSerDe'
                    STORED AS INPUTFORMAT
                        'org.apache.hadoop.hive.ql.io.avro.AvroContainerInputFormat'
                    OUTPUTFORMAT
                        'org.apache.hadoop.hive.ql.io.avro.AvroContainerOutputFormat'
                    TBLPROPERTIES (
                        'avro.schema.url'='file:///tmp/openskinSchema.avsc'
                    )
        """)
    # Tracked table        
    cursor.execute("""
            CREATE TABLE IF NOT EXISTS trackedSkins(
                id STRING
            )
    """)

def insert_into_tracked_skins(id: str):
    cursor.execute(f"""
        INSERT INTO trackedSkins (id) VALUES ('{id}')
    """)

    connection.commit()

    # call job to update 


def get_tracked_skins_hdfs():
    
    cursor.execute("""
        SELECT id FROM trackedSkins
    """)
    
    tracked_skins = cursor.fetchall()
    
    return tracked_skins

def upload_skin_to_hdfs(id: str, name: str, item: str, observed_at: datetime, price: float): # More data??
    cursor.execute(f"""
        INSERT INTO TABLE openSkin
        ('{id}', '{name}', '{item}', '{observed_at}', {price})
    """)