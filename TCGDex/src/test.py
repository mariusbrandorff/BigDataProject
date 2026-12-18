from pyhive import hive
import json
from fastavro import parse_schema

with open("pokemonSchema.avsc") as f:
    schema = json.load(f)

parse_schema(schema)

print("Avro schema is valid!")

connection = hive.Connection(
    host="localhost",
    port=10000,
    username="hive",
    database="default"
    )
    
cursor = connection.cursor()

cursor.execute("DROP TABLE IF EXISTS pokemonCards")
cursor.execute("""
                CREATE TABLE pokemonCards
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
   



cursor.execute("DESCRIBE pokemonCards")
for column in cursor.fetchall():
    print(column)