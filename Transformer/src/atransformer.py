from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
import io
from itertools import groupby
import logging
import pickle
import json
from time import monotonic, sleep
from typing import Generator, Literal, TypedDict
import pyarrow
from threading import Event
import fastavro
from fastavro import parse_schema, schemaless_reader
from fastavro.types import AvroMessage, Schema
from pyarrow import parquet
from kafka import KafkaConsumer, KafkaProducer
from kafka.consumer.fetcher import ConsumerRecord
from hdfs import InsecureClient as HDFSClient
import hashlib
from hdfs.util import HdfsError

from helper import humanbytes

@dataclass
class SchemaContainer:
    schema: Schema
    start: int
    end: int | None = None

    def __hash__(self) -> int:
        return hash(self.start) + hash(self.end)

class PrunedParquet(TypedDict):
    id: str
    bid: float
    high: float
    low: float
    timestamp: datetime

# Pyarrow schema
PrunedParquetSchema: pyarrow.Schema = pyarrow.schema([
    pyarrow.field("id", pyarrow.string()),
    pyarrow.field("bid", pyarrow.float64()),
    pyarrow.field("high", pyarrow.float64()),
    pyarrow.field("low", pyarrow.float64()),
    pyarrow.field("timestamp", pyarrow.timestamp("us")),
])

class ATransformer:
    """docstring for ATransformer."""
    # region Constants & Variables
    # Constants
    hdfs_folder = "/ingestion"

    # Variables
    in_topic: str
    bootstrap_servers: str
    hdfs_host: str

    schemas: list[SchemaContainer] = []

    # endregion

    def __init__(self, in_topic: str, bootstrap_servers: str, hdfs_host: str):
        self.in_topic = in_topic
        self.bootstrap_servers = bootstrap_servers
        self.hdfs_host = hdfs_host
        self.schemas = []

    # region Properties
    _LOGGER: logging.Logger | None = None
    @property
    def LOGGER(self):
        if self._LOGGER == None:
            self._LOGGER = logging.getLogger(self.__class__.__name__)
            self._LOGGER.setLevel(logging.INFO)
        return self._LOGGER


    _kafka_consumer: KafkaConsumer | None = None
    @property
    def kafka_consumer(self) -> KafkaConsumer:
        if self._kafka_consumer == None:
            self._kafka_consumer = KafkaConsumer(
                self.in_topic,
                bootstrap_servers=self.bootstrap_servers,
                group_id=f"transformer-{self.topic_name}",
                enable_auto_commit=False,
                auto_offset_reset="earliest"
            )
        return self._kafka_consumer

    _kafka_producer: KafkaProducer | None = None
    
    @property
    def kafka_producer(self) -> KafkaProducer:
        if self._kafka_producer == None:
            self._kafka_producer = KafkaProducer(bootstrap_servers=self.bootstrap_servers)
        return self._kafka_producer

    _hdfs: HDFSClient | None = None
    @property
    def hdfs(self) -> HDFSClient:
        if self._hdfs == None:
            self._hdfs = HDFSClient(self.hdfs_host, "root")
        return self._hdfs

    _topic_name: str | None = None
    @property
    def topic_name(self) -> str:
        if self._topic_name == None:
            self._topic_name = self.in_topic[:-4] # Remove _out
        return self._topic_name
    # endregion


    # region Setup
    def setup_hdfs(self):
        self.hdfs.makedirs(self.hdfs_inter_path("avro"), 777)
        self.hdfs.makedirs(self.hdfs_inter_path("parquet"), 777)
        self.hdfs.makedirs(self.hdfs_inter_path("schemas"), 777)



    # endregion


    def run(self, stop: Event):
        self.LOGGER.info(f"Starting {self.topic_name} transformer")
        try:
            self.setup_hdfs()
            self.load_schemas()
            self.consume(stop)
        finally:
            if self._kafka_consumer is not None:
                self._kafka_consumer.close(autocommit=False)
            self.LOGGER.info(f"Stopped {self.topic_name} transformer")

    def consume(self, stop: Event):
        batch: list[ConsumerRecord] = []
        deadline = 0.0

        while not stop.is_set():
            polled = self.kafka_consumer.poll(timeout_ms=500, max_records=160 - len(batch))
            if polled and not batch:
                deadline = monotonic() + 3
            for records in polled.values():
                batch.extend(records)

            if batch and (len(batch) >= 160 or monotonic() >= deadline):
                self.handle_messages(batch)
                batch = []

        if batch:  # flush what's left on a clean stop
            self.handle_messages(batch)


    def handle_messages(self, messages: list[ConsumerRecord]):
        """Handles types and conversions, saves avro and transforms avro to parquet"""
        messages = sorted(messages, key=lambda m: m.timestamp)

        self.LOGGER.info(f"Handling {len(messages)} messages at once for {self.topic_name}")

        data: dict[SchemaContainer, list[AvroMessage]] = {}
        for msg in messages:
            if (not isinstance(msg.value, bytes)):
                raise Exception("Message received wasn't in bytes")
            
            first_byte = msg.value[:1]
            if first_byte == b"\x01": # Schema
                self.handle_schema(msg)
                continue

            retries = 1
            while len(self.schemas) == 0:
                sleep(1 * retries)
                retries += 1
                if retries >= 5: break

            if len(self.schemas) == 0:
                raise Exception("No schema provided before attempting to receive message")

            avro_msg, schema = self.handle_message(msg)
            
            if schema not in data.keys():
                data[schema] = []
            data[schema].append(avro_msg)

        with ThreadPoolExecutor(2) as pool:
            futures = [pool.submit(self.save_avro, data), pool.submit(self.save_parquet, data)] # type: ignore
            for future in futures:
                future.result()  # re-raises exceptions

        self.kafka_consumer.commit()


    def handle_schema(self, msg: ConsumerRecord):
        raw = json.loads(msg.value[1:].decode("utf-8"))
        
        self.hdfs.write(f"{self.hdfs_path('schemas')}/{msg.timestamp}.json", json.dumps(raw).encode(), True)

        self.add_schema(raw, msg.timestamp)

    def load_schemas(self):
        try:
            files: list[str] = self.hdfs.list(self.hdfs_path('schemas')) # type: ignore
            self.LOGGER.info(f"Found {len(files)} schemas to load")
            for name in sorted(files, key=lambda n: int(n.split(".")[0])):
                with self.hdfs.read(f"{self.hdfs_path('schemas')}/{name}", encoding="utf-8") as f:
                    if (isinstance(f, Generator)): raise Exception()

                    self.add_schema(json.loads(f.read()), int(name.split(".")[0]))
            self.LOGGER.info(f"{len(self.schemas)} schemas loaded")
        except Exception:
            self.LOGGER.warn("No schemas found")
                
    def add_schema(self, raw: dict, time: int):
        new_schema = SchemaContainer(parse_schema(raw), time)
        if (len(self.schemas) > 0):
            last_schema = self.schemas[-1]
            last_schema.end = new_schema.start

        self.schemas.append(new_schema)
        

    def handle_message(self, msg: ConsumerRecord) -> tuple[AvroMessage, SchemaContainer]:
        bytes_reader = io.BytesIO(msg.value[1:])

        current_schema = next(
            (
                sc for sc in self.schemas
                if sc.start <= msg.timestamp and (sc.end is None or msg.timestamp < sc.end)
            ),
            None,
        )
        if current_schema is None:
            raise ValueError(
                f"No schema covers timestamp {msg.timestamp} (offset {msg.offset})"
            )
        
        avro_msg = schemaless_reader(bytes_reader, current_schema.schema)

        return avro_msg, current_schema

    # region Avro

    def avro_name(self, value: list[dict]) -> str:
        file_hash = hashlib.sha256(pickle.dumps(value)).hexdigest()
        return f"{file_hash}.avro"

    def save_avro(self, value: dict[SchemaContainer, list[AvroMessage]]):
        if isinstance(value, dict):
            for schema, v in value.items():
                buf = io.BytesIO()
                fastavro.writer(buf, schema.schema, v)
                filename = f"{self.hdfs_folder}/avro/topic={self.topic_name}/{self.avro_name(v)}" # type: ignore
                try:
                    self.hdfs.write(filename, buf.getvalue(), overwrite=False, permission=777)
                except HdfsError as e:
                    if "already exists" not in str(e): raise
                    self.LOGGER.info(f"Avro file already exist, therefore skipping: {filename}")
                
    # endregion
    # region Parquet

    def parquet_name(self, value: list[PrunedParquet]):
        file_hash = hashlib.sha256(pickle.dumps(value)).hexdigest()
        return f"{file_hash}.parquet"

    def group_parquet(self, v: list[dict]) -> dict[str, list[dict]]:
        """Group the parquet data into groups based on source"""
        return {"base": v}

    def prune_parquet(self, v: dict) -> PrunedParquet:
        """Converts avro to parquet"""
        # Done in specific transformer classes
        return PrunedParquet(**v)


    def save_parquet(self, value: dict[SchemaContainer, list[dict]]):
        for schema_c, v in value.items():
            for source, v in self.group_parquet(v).items():
                pruned_v = [self.prune_parquet(_v) for _v in v]
                
                for date, day_v in groupby(pruned_v, key=lambda x: x["timestamp"].date()):
                    day_v = list(day_v)
                
                    table = pyarrow.Table.from_pylist(day_v, schema=PrunedParquetSchema)
                    filename = f"{self.hdfs_folder}/parquet/topic={self.topic_name}/source={source}/dt={date}/{self.parquet_name(day_v)}".replace(" ", "_")

                    buf = io.BytesIO()
                    parquet.write_table(table, buf) # Write to memory
                    self.LOGGER.info(f"Writing file {humanbytes(buf.getbuffer().nbytes)}")

                    self.hdfs.write(filename, buf.getvalue(), overwrite=True, permission=777)
                    self.kafka_producer.send(f"{self.topic_name}_out_parquet", buf.getvalue())
    # endregion

    def hdfs_inter_path(self, intermediary: Literal['avro', 'parquet', 'schemas']):
        return f"{self.hdfs_folder}/{intermediary}"

    def hdfs_path(self, intermediary: Literal['avro', 'parquet', 'schemas']):
        """"Intermediary is 'avro' or 'parquet'"""""
        return f"{self.hdfs_inter_path(intermediary)}/topic={self.topic_name}/"

    
