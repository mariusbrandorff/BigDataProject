import asyncio
from datetime import datetime
import io
import logging
from syslog import LOG_INFO
import threading
import time

import avro
import avro.schema
import avro.io
from kafka import KafkaConsumer, KafkaProducer
from kafka.consumer.fetcher import ConsumerRecord
from signalrcore.aio.aio_hub_connection_builder import (
    AIOBaseHubConnection,
    AIOHubConnectionBuilder,
)
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from hive import AnalyticsEvent
from models import json_to_tick, to_avro_tick

NEW_MSG = b"\x00"
NEW_SCHEMA = b"\x01"

logger = logging.getLogger(__name__)

class BiquoteHandler:

    conn: AIOBaseHubConnection
    conn_open: bool = False
    kafka_thread: threading.Thread | None
    symbols: set[str] = set()

    # Env
    in_topic: str
    out_topic: str
    bootstrap_servers: str
    hive_host: str

    """docstring for BiquoteHandler."""

    def __init__(self, in_topic: str, out_topic: str, bootstrap_servers: str, hive_host: str):
        self.conn = (
            AIOHubConnectionBuilder()
            .with_url("https://biquote.io/hubs/tick", options={"verify_ssl": False})
            .configure_logging(logging.WARNING)
            .build()
        )

        self.conn.on_open(self.on_open)
        self.conn.on_close(self.on_close)
        self.conn.on_error(lambda data: self.on_error(data.error))
        self.conn.on("ReceiveTick", self.receive_tick)

        self.in_topic = in_topic
        self.out_topic = out_topic
        self.bootstrap_servers = bootstrap_servers
        self.hive_host = hive_host

    # Init extras
    _topic_name: str | None = None
    @property
    def topic_name(self) -> str:
        if self._topic_name == None:
            self._topic_name = self.out_topic[:-4] # Remove _out
        return self._topic_name

    ## Kafka
    @property
    def kafka_consumer(self) -> KafkaConsumer:
        return KafkaConsumer(
            self.in_topic,
            bootstrap_servers=self.bootstrap_servers,
            group_id=f"ingestion-{self.in_topic}",
            enable_auto_commit=False,
            auto_offset_reset="earliest"
        )

    _kafka_producer: KafkaProducer | None = None

    @property
    def kafka_producer(self) -> KafkaProducer:
        if self._kafka_producer is None:
            self._kafka_producer = KafkaProducer(
                bootstrap_servers=self.bootstrap_servers
            )
        return self._kafka_producer

    ## Avro

    _schema: avro.schema.Schema | None = None
    _schema_time: datetime  # Maybe not needed

    @property
    def schema(self) -> avro.schema.Schema:
        """Returns the avro schema. If any changes have been made since last return, it loads the new schema."""
        if self._schema is None:
            schema_str = open("schema.avsc").read()
            self._schema = avro.schema.parse(schema_str)
            self.kafka_producer.send(self.out_topic, NEW_SCHEMA + schema_str.encode("utf-8"))
        return self._schema

    # Properties
    @property
    def is_running(self):
        if (
            self.conn_open
            and self.kafka_thread is not None
            and self.kafka_thread.is_alive()
        ):
            return True
        return False

    # Public methods
    async def start(self):
        await self.conn.start()

        logger.info("Loading symbols")
        start = time.time()
        await self.load_symbols()
        logger.info(f"Loading {len(self.symbols)} symbols took {time.time() - start:.2f}s")

        self.kafka_thread = threading.Thread(None, self.kafka_listen, daemon=True)
        self.kafka_thread.start()

    async def load_symbols(self):
        session: Session | None = None
        retries = 0
        while (session == None):
            try:
                engine = create_engine(f'hive://{self.hive_host}/analytics')
                factory = sessionmaker(bind=engine)
                session = factory()
            except Exception as e:
                if retries < 3:
                    logger.warning("Failed to connect to hive, retrying in 5 seconds")
                    await asyncio.sleep(5)
                    continue
                logger.error("Failed to connect to hive after 3 retries")
                raise e
        instances = session.query(AnalyticsEvent).where(AnalyticsEvent.topic == self.topic_name)
        await self.new_symbol([i.id for i in instances])

    # Signal
    def on_open(self):
        self.conn_open = True

    def on_close(self):
        self.conn_open = False

    def on_error(self, error: Exception):
        self.conn_open = False
        raise error

    def receive_tick(self, k: list):
        ticks = [json_to_tick(t) for t in k]

        for (
            tick
        ) in (
            ticks
        ):  # For every tick (despite that fact that we have yet to observe multiple ticks in one response)
            writer = avro.io.DatumWriter(self.schema)
            bytes_writer = io.BytesIO()
            encoder = avro.io.BinaryEncoder(bytes_writer)
            writer.write(to_avro_tick(tick), encoder)
            raw_bytes = NEW_MSG + bytes_writer.getvalue()
            self.kafka_producer.send(self.out_topic, raw_bytes)

    # Kafka
    def kafka_listen(self):
        msg: ConsumerRecord
        consumer = self.kafka_consumer
        for msg in consumer:
            if not isinstance(msg, ConsumerRecord):
                print("Something wrong!?")
                raise Exception(
                    "Message from kafka wasn't the expected type: ConsumerRecord"
                )

            symbol: str | None = None
            if isinstance(msg.value, bytes):
                symbol = msg.value.decode("utf-8")  # Correct format or not?

            if symbol is not None:
                threading.Thread(
                    None, asyncio.run(self.new_symbol(symbol)), daemon=True
                ).start()
                consumer.commit()

    async def new_symbol(self, symbol: str | list[str]) -> None:
        """Append the new symbol to existing subscription list
        and subscribe through biquote websocket"""
        old_symbols = self.symbols.copy()

        if (isinstance(symbol, str)): self.symbols.add(symbol)
        else: self.symbols.update(symbol)

        new_symbols = self.symbols.difference(old_symbols)
        print("New symbols:", new_symbols)

        if self.conn_open:
            await self.conn.invoke("Subscribe", [[*new_symbols],])
        else:
            logging.warning(
                "Symbol added whilst connection not open, not invoking subscribe"
            )
