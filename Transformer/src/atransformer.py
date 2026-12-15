from dataclasses import dataclass
from datetime import datetime
import io
import pickle
import json
from time import sleep
from typing import Literal, TypedDict
import pyarrow
from threading import Thread
import fastavro
from fastavro import parse_schema, schemaless_reader
from fastavro.types import AvroMessage, Schema
from pyarrow import parquet
from kafka import KafkaConsumer
from kafka.consumer.fetcher import ConsumerRecord
from hdfs import InsecureClient as HDFSClient
import hashlib

from batcher import Batcher
from helper import humanbytes

@dataclass
class SchemaContainer: #TODO: Better name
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

class ATransformer:
    """docstring for ATransformer."""


    in_topic: str
    bootstrap_servers: str
    hdfs_host: str


    def __init__(self, in_topic: str, bootstrap_servers: str, hdfs_host: str):
        self.in_topic = in_topic
        self.bootstrap_servers = bootstrap_servers
        self.hdfs_host = hdfs_host


    _kafka_consumer: KafkaConsumer | None = None

    @property
    def kafka_consumer(self) -> KafkaConsumer:
        if self._kafka_consumer == None:
            self._kafka_consumer = KafkaConsumer(
                self.in_topic, bootstrap_servers=self.bootstrap_servers, auto_offset_reset="earliest"
            )
        return self._kafka_consumer


    hdfs_folder = "/ingestion"
    _hdfs: HDFSClient | None = None

    @property
    def hdfs(self) -> HDFSClient:
        if self._hdfs == None:
            self._hdfs = HDFSClient(self.hdfs_host, "root")
        return self._hdfs

    def hdfs_path(self, intermediary: Literal['avro', 'parquet']):
        """"Intermediary is 'avro' or 'parquet'"""""
        return f"{self.hdfs_folder}/{intermediary}/topic={self.topic_name}/"

    def setup_hdfs(self):
        self.hdfs.makedirs(self.hdfs_path("avro"), 777)
        self.hdfs.makedirs(self.hdfs_path("parquet"), 777)

    _topic_name: str | None = None

    @property
    def topic_name(self) -> str:
        if self._topic_name == None:
            self._topic_name = self.in_topic[:-4] # Remove _out
        return self._topic_name

    schemas: list[SchemaContainer] = []


    def run(self):
        print(f"Starting {self.topic_name} transformer")
        self.setup_hdfs()

        msg: ConsumerRecord
        batcher = Batcher(160, self.handle_message, 3000)

        for msg in self.kafka_consumer:
            if not isinstance(msg, ConsumerRecord):
                print("Something wrong!?")
                raise Exception(
                    "Message from kafka wasn't the expected type: ConsumerRecord"
                )
            batcher.add(msg)


    def handle_message(self, messages: list[ConsumerRecord]):
        """Handles types and conversions, saves avro and transforms avro to parquet"""
        messages = sorted(messages, key=lambda m: m.timestamp)
        print(f"Handling {len(messages)} messages at once for {self.topic_name}")
        data: dict[SchemaContainer, list[AvroMessage]] = {}
        for msg in messages:
            if (isinstance(msg.value, bytes)):
                first_byte = msg.value[:1]
                # print(first_byte)
                if first_byte == b"\x01": # Schema
                    # TODO: if two threads have a new shcema at the same time, how to handle?
                    new_schema = SchemaContainer(parse_schema(json.loads(msg.value[1:].decode("utf-8"))), msg.timestamp)
                    if (len(self.schemas) > 0):
                        last_schema = self.schemas[-1]
                        last_schema.end = new_schema.start
                    self.schemas.append(new_schema)
                    continue
                retries = 1
                while len(self.schemas) == 0:
                    sleep(1 * retries)
                    retries += 1

                    if retries >= 5: break
                if len(self.schemas) == 0:
                    raise Exception("No schema provided before attempting to receive message")

                bytes_reader = io.BytesIO(msg.value[1:])

                # print(self.schemas)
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
                if current_schema not in data.keys():
                    data[current_schema] = []
                data[current_schema].append(schemaless_reader(bytes_reader, current_schema.schema))

        avro_thread = Thread(None, target=self.save_avro, args=(data,))
        parquet_thread = Thread(None, target=self.save_parquet, args=(data,))

        avro_thread.start()
        parquet_thread.start()

        avro_thread.join()
        parquet_thread.join()


    def avro_name(self, value: list[dict]) -> str:
        file_hash = hashlib.sha256(pickle.dumps(value)).hexdigest()
        return f"{file_hash}.avro"

    def save_avro(self, value: dict[SchemaContainer, list[AvroMessage]]):
        # if isinstance(value, Dict):
        #     name = self.avro_name(value)
        #     print(name)
        #     # self.hdfs.write(f"/ingestion/avro/{self.topic_name}/{name}", data=value)
        if isinstance(value, dict):
            for schema, v in value.items():
                buf = io.BytesIO()
                fastavro.writer(buf, schema.schema, v)
                filename = f"{self.hdfs_folder}/avro/topic={self.topic_name}/{self.avro_name(v)}" # type: ignore
                self.hdfs.write(filename, buf.getvalue(), overwrite=False, permission=777)
                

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
                table = pyarrow.Table.from_pylist(pruned_v)
                filename = f"{self.hdfs_folder}/parquet/topic={self.topic_name}/source={source}/{self.parquet_name(pruned_v)}"

                buf = io.BytesIO()
                parquet.write_table(table, buf) # Write to memory
                print(f"Writing file {humanbytes(buf.getbuffer().nbytes)}")

                self.hdfs.write(filename, buf.getvalue(), overwrite=True, permission=777)

