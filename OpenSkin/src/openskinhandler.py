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

class OpenSkinHandler:
    
    # Env
    in_topic: str
    out_topic: str
    bootstrap_servers: str

    def __init__(self, in_topic: str, out_topic: str, bootstrap_servers: str):
        self.in_topic = in_topic
        self.out_topic = out_topic
        self.bootstrap_servers = bootstrap_servers

        self.skins: set[str] = set()

        self.kafka_thread: threading.Thread | None = None
        self.retrieve_thread: threading.Thread | None = None
        self._kafka_producer: KafkaProducer | None = None
        self._schema : avro.schema.Schema | None = None

        # Might delete
        """
        with open("openskinSchema.avsc", "r") as schema_file:
            self.schema = avro.schema.parse(schema_file.read())
        """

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
            self._schema = avro.schema.parse(open("openskinSchema.avsc").read())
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
        # thread listens for new skins to track.
        self.kafka_thread = threading.Thread(None, self.kafka_listen, daemon=True)

        #fetches information about tracked skins
        self.retrieve_thread = threading.Thread(None, self.retrieve_skins, daemon=True)
        
        self.kafka_thread.start()
        self.retrieve_thread.start()

    # Convert skin objects into Avro bytes
    def serialize(self, skin) -> bytes:
        writer = avro.io.DatumWriter(self.schema)
        bytes_writer = io.BytesIO()
        encoder = avro.io.BinaryEncoder(bytes_writer)
        """writer.write({ # more data?
            "id": skin.id,
            "name": skin.name,
            "item": skin.item,
            "observed_at": datetime.now(timezone.utc),
            "openskin": skin.retrieve_skins() #hmmmmm
        }, encoder)"""
        writer.write(to_avro_skin(skin), encoder)

        return bytes_writer.getvalue()

    # Listen for new Skin IDs
    def kafka_listen(self):
        msg: ConsumerRecord
        consumer = self.kafka_consumer
        
        for msg in consumer:
            skin = msg.value.decode("utf-8")

            if skin not in self.skins:
                print(f"Recieved new skin: {skin}")
                self.process_skin(skin)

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

        future = self.kafka_producer.send(self.out_topic, value = data, key = skin) #Skin ID??
        future.get(timeout=10)                    
        self.skins.add(skin_id) # Skin ID??

        return skin

    # Periodically fetch information about tracked skins
    def retrieve_skins(self):
        while True:
            if self.skins:
                try:
                    skins = get_skins(list(self.skins))
                    for skin in skins:
                        skin_data = to_avro_skin(skin)
                        
                        writer = avro.io.DatumWriter(self.schema)
                        bytes_writer = io.BytesIO()
                        encoder = avro.io.BinaryEncoder(bytes_writer)
                        
                        writer.write(skin_data, encoder)
                        avro_bytes = bytes_writer.getvalue()

                        self.kafka_producer.send(self.out_topic, value=avro_bytes)                     
                except Exception as e:
                    print(f"Error fecthing from OpenSkin: {e}")

            time.sleep(60) # Every minut

    def get_tracked_skins(self):
        return self.skins

    def populate_tracked_skins(self, skin_id: str):
        self.skins.add(skin_id)