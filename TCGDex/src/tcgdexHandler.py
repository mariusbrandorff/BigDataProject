import io
import httpx
import threading

import avro
import avro.io
import avro.schema
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from hive import AnalyticsEvent

#kafka imports

from kafka import KafkaConsumer, KafkaProducer
from tcgdexsdk import TCGdex

NEW_MSG = b"\x00"
NEW_SCHEMA = b"\x01"

class TCGDexHandler:
    def __init__(self, in_topic: str, out_topic: str, bootstrap_servers: str, hive_host: str):
        self.kafka_thread: threading.Thread | None = None
        self.cards: set[str] = set()

        self.in_topic = in_topic
        self.out_topic = out_topic
        self.bootstrap_servers = bootstrap_servers
        self.hive_host = hive_host

        self._kafka_producer: KafkaProducer | None = None
        self._schema: avro.schema.Schema | None = None

        
    _topic_name: str | None = None
    @property
    def topic_name(self) -> str:
        if self._topic_name == None:
            self._topic_name = self.out_topic[:-4] # Remove _out
        return self._topic_name

    ## Kafka consumer and producer
    @property
    def kafka_consumer(self) -> KafkaConsumer:
        return KafkaConsumer(self.in_topic, bootstrap_servers=self.bootstrap_servers)
    
    

    @property
    def kafka_producer(self) -> KafkaProducer:
        if self._kafka_producer is None:
            self._kafka_producer = KafkaProducer(bootstrap_servers=self.bootstrap_servers)
        return self._kafka_producer

    

    @property
    def schema(self) -> avro.schema.Schema:
        """Returns the avro schema. If any changes have been made since last return, it loads the new schema."""
        if self._schema is None:
            schema_path = Path(__file__).parent / "pokemonSchema.avsc"
            schema_str = schema_path.read_text(encoding=("utf-8"))

            #self._schema = avro.schema.parse(open("pokemonSchema.avsc").read())
            self._schema = avro.schema.parse(schema_str)

            future = self.kafka_producer.send(
                self.out_topic, 
                NEW_SCHEMA + schema_str.encode("utf-8")
            )
            future.get(timeout=10)

            print("TCGdex Avro schema was sent")
        
        return self._schema

    @property
    def is_running(self):
        if (
            self.kafka_thread is not None
            and self.kafka_thread.is_alive()
        ):
            return True
        return False

    # Public methods
    def start(self):
        print("Starting handler")
        print("Loading cards")
        self.load_cards()
        print(f"Loaded {len(self.cards)} cards")
        self.kafka_thread = threading.Thread(None, self.kafka_listen, daemon=True)
        self.kafka_thread.start()

    def load_cards(self):
        engine = create_engine(f"hive://{self.hive_host}/analytics")
        factory = sessionmaker(bind=engine)

        with factory() as session:
            instances = (
                session.query(AnalyticsEvent)
                .where(AnalyticsEvent.topic == self.topic_name)
                .distinct()
            )

            self.populate_tracked_cards([
                i.id.rsplit("_", 1)[0]
                for i in instances
            ])


    # Serialize a card to Avro format.
    def serialize(self, card) -> bytes:
        writer = avro.io.DatumWriter(self.schema)
        bytes_writer = io.BytesIO()
        encoder = avro.io.BinaryEncoder(bytes_writer)
        writer.write({
                    "id": card.id,
                    "name": card.name,
                    "serie": card.set.name,
                    "set": card.set.id,
                    "observed_at": datetime.now(timezone.utc),
                    "variants": {
                        "normal": card.variants.normal,
                        "reverse": card.variants.reverse,
                        "holo": card.variants.holo,
                        "firstEdition": card.variants.firstEdition,
                        "wPromo": card.variants.wPromo,
                    },
                    "tcgplayer": self.get_card_price(card.id),
                }, encoder)
        return NEW_MSG + bytes_writer.getvalue()

    def get_card_price(self, card_id: str) -> dict | None:
        """Fetch the price of a card from the TCGdex API."""
        url = f"https://api.tcgdex.net/v2/en/cards/{card_id}"

        response = httpx.get(url, timeout=10)
        response.raise_for_status() # Håndter error ellers crasher den

        data = response.json()

        if response.status_code != 200 or "pricing" not in data:
            print(f"Failed to fetch price for card {card_id}: {data}")
            return None
        
        pricing = data.get("pricing") or {}
        tcgplayer = pricing.get("tcgplayer") or {}
        
        updated = tcgplayer.get("updated")
        
        return {
            "updated": datetime.fromisoformat(
                updated.replace("Z", "+00:00")
            ) 
            if updated else None,
            "unit": tcgplayer.get("unit"),
            "normal": tcgplayer.get("normal"),
            "reverse": tcgplayer.get("reverse")
        }
        

    def process_card(self, card_id: str):
        """Fetch the card data from the TCGdex API and serialize it to Avro format."""
        tcgdex = TCGdex()
        
        try:
            card = tcgdex.card.getSync(card_id)
        except Exception as e:
            print(f"Error occurred while fetching card {card_id}: {e}")
            self.cards.remove(card_id)
            raise Exception(f"Error occurred while fetching card {card_id}: {e}") from e    
       

        data = self.serialize(card)

        future = self.kafka_producer.send(self.out_topic, value = data, key = card_id.encode("utf-8"))
        future.get(timeout=10)
        self.cards.add(card_id)
        return card
    
    def get_tracked_cards(self):
        return self.cards

    def populate_tracked_cards(self, card_id: str | list[str]):
        if (isinstance(card_id, list)):
            for _card_id in card_id: self.cards.add(_card_id)
            return
        self.cards.add(card_id)
    
    def kafka_listen(self):

        consumer = self.kafka_consumer
        for message in consumer:
            card_id = message.value.decode("utf-8")

            if card_id not in self.cards:
                print(f"Received new card ID: {card_id}")
                # Fetch the card data from the TCGdex API
                try:
                    self.process_card(card_id)
                except Exception as e:
                    print(e)