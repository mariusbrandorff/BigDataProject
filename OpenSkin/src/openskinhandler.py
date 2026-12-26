import threading
import time

from kafka import KafkaConsumer, KafkaProducer
from kafka.consumer.fetcher import ConsumerRecord

from openskin import get_skins
from models import to_avro_skin

import avro
import avro.schema
import avro.io
import io

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, text

NEW_MSG = b"\x00"
NEW_SCHEMA = b"\x01"

class OpenSkinHandler:
    
    # Env
    in_topic: str
    out_topic: str
    bootstrap_servers: str
    hive_host: str

    def __init__(
        self,
        in_topic: str,
        out_topic: str,
        bootstrap_servers: str,
        hive_host: str,
    ):
        self.in_topic = in_topic
        self.out_topic = out_topic
        self.bootstrap_servers = bootstrap_servers
        self.hive_host = hive_host

        self.skins: set[str] = set()

        self.kafka_thread: threading.Thread | None = None
        self.retrieve_thread: threading.Thread | None = None
        self._kafka_producer: KafkaProducer | None = None
        self._schema : avro.schema.Schema | None = None

    @property
    def kafka_consumer(self) -> KafkaConsumer:
        return KafkaConsumer(
            self.in_topic,
            bootstrap_servers=self.bootstrap_servers
        )

    # Publish serialized messages
    @property
    def kafka_producer(self) -> KafkaProducer:
        if self._kafka_producer is None:
            self._kafka_producer = KafkaProducer(
                bootstrap_servers=self.bootstrap_servers
            )
        return self._kafka_producer

    @property
    def schema(self) -> avro.schema.Schema:
        """Returns the avro schema. If any changes have been made since last return, it loads the new schema."""
        if self._schema is None:
            # schema_path = Path(__file__).parent.parent / "openskinSchema.avsc"
            schema_path = Path("openskinSchema.avsc")
            schema_str = schema_path.read_text(encoding=("utf-8"))
            self._schema = avro.schema.parse(schema_str)
            
            future = self.kafka_producer.send(
                self.out_topic, 
                partition=0,
                value=NEW_SCHEMA + schema_str.encode("utf-8")
            )
            future.get(timeout=10)

            print("Openskin Avro schema was sent")

        return self._schema

    @property
    def is_running(self):
        if (
            self.kafka_thread is not None
            and self.kafka_thread.is_alive()
        ):
            return True
        return False

    def start(self):
        self.load_tracked_skins()
        self.kafka_thread = threading.Thread(None, self.kafka_listen, daemon=True)
        self.retrieve_thread = threading.Thread(None, self.retrieve_skins, daemon=True)

        self.kafka_thread.start()
        self.retrieve_thread.start()

    def load_tracked_skins(self):
        while True:
            engine = None
            try:
                engine = create_engine(f"hive://{self.hive_host}/analytics")
                with engine.connect() as connection:
                    rows = connection.execute(
                        text("SELECT DISTINCT id FROM events WHERE topic = 'openskin'")
                    )
                    self.skins.update(row[0] for row in rows if row[0])
                print(f"Restored {len(self.skins)} tracked CS items from Hive", flush=True)
                return
            except Exception as e:
                print(f"Could not load tracked CS items from Hive: {e}; retrying in 5 seconds", flush=True)
                time.sleep(5)
            finally:
                if engine is not None:
                    engine.dispose()

    # Convert skin objects into Avro bytes
    def serialize(self, skin) -> bytes:
        writer = avro.io.DatumWriter(self.schema)
        bytes_writer = io.BytesIO()
        encoder = avro.io.BinaryEncoder(bytes_writer)

        writer.write(to_avro_skin(skin), encoder)

        return NEW_MSG + bytes_writer.getvalue()
    
    # Listen for new Skin IDs
    def kafka_listen(self):
        msg: ConsumerRecord
        consumer = self.kafka_consumer
        
        for msg in consumer:
            skin = msg.value.decode("utf-8")

            if skin not in self.skins:
                print(f"Recieved new skin: {skin}")

                try:
                    self.process_skin(skin)
                except Exception as e:
                    print(f"Error processing skin: {skin}: {e}")

    # Register new Skin IDs in self.skins
    def process_skin(self, skin_id: str):
        if skin_id is None:
            print(f"no {skin_id} were found")
            return

        skins = get_skins([skin_id])
        if not skins:
            print(f"Skin with {skin_id} not found")
            return

        skin = skins[0] #for nu

        data = self.serialize(skin)

        future = self.kafka_producer.send(
            self.out_topic, 
            partition=0,
            value = data, 
            key = skin.item.encode("utf-8")) 
        future.get(timeout=10)                    
        self.skins.add(skin_id) 

        return skin

    # Periodically fetch information about tracked skins
    def retrieve_skins(self):
        while True:
            if self.skins:
                try:
                    skins = get_skins(list(self.skins))

                    for skin in skins:
                        avro_bytes = self.serialize(skin)

                        self.kafka_producer.send(
                            self.out_topic, 
                            partition=0,
                            value=avro_bytes, 
                            key=skin.item.encode("utf-8"))    

                    self.kafka_producer.flush()   
                    
                except Exception as e:
                    print(f"Error fecthing from OpenSkin: {e}")

            time.sleep(60) # Every minut

    def get_tracked_skins(self):
        return self.skins

    def populate_tracked_skins(self, skin_id: str):
        self.skins.add(skin_id)