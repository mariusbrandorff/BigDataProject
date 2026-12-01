from abc import abstractmethod
import io
import sys
import json
from threading import Thread
from typing import ByteString, Dict
from fastavro import parse_schema, schemaless_reader
from fastavro.types import AvroMessage, Schema
from kafka import KafkaConsumer, KafkaProducer
from kafka.consumer.fetcher import ConsumerRecord
from hdfs import InsecureClient
import hashlib

import pandas as pd

from helper import humanbytes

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
    
    
    _hdfs: InsecureClient | None = None

    @property
    def hdfs(self) -> InsecureClient:
        if self._hdfs == None:
            self._hdfs = InsecureClient(self.hdfs_host, "root")
        return self._hdfs


    _topic_name: str | None = None

    @property
    def topic_name(self) -> str:
        if self._topic_name == None:
            self._topic_name = self.in_topic[:-4] # Remove _out
        return self._topic_name

    schema: Schema | None = None


    def run(self):
        msg: ConsumerRecord
        batch: list[ConsumerRecord] = []

        for msg in self.kafka_consumer:
            if not isinstance(msg, ConsumerRecord):
                print("Something wrong!?")
                raise Exception(
                    "Message from kafka wasn't the expected type: ConsumerRecord"
                )
            batch.append(msg)
            if (len(batch) > 8):
                print(f"Batch size in mem {humanbytes(sys.getsizeof(batch)*7)}")
                Thread(self.handle_message(batch.copy()), daemon=True).start()
                batch.clear()


    def handle_message(self, msg: ConsumerRecord):
        """Handles types and conversions, saves avro and transforms avro to parquet"""
        if (isinstance(msg.value, bytes)):
            first_byte = msg.value[:1]
            if first_byte == b"\x01": # Schema
                self.schema = parse_schema(json.loads(msg.value[1:].decode("utf-8")))
                return
            if self.schema == None:
                raise Exception("No schema provided before attempting to receive message")
            
            bytes_reader = io.BytesIO(msg.value[1:])
        
            data = schemaless_reader(bytes_reader, self.schema)

            avro_thread = Thread(None, self.save_avro(data))
            parquet_thread = Thread(None, self.save_parquet(data))
            
            avro_thread.start()
            parquet_thread.start()

            avro_thread.join()
            parquet_thread.join()

            
    def avro_name(self, value: dict) -> str:
        file_hash = hashlib.sha256(str(value).encode("utf-8")).hexdigest()
        return f"{file_hash}.avro"
    
    def save_avro(self, value: AvroMessage):
        if isinstance(value, Dict):
            name = self.avro_name(value)
            print(name)
            # self.hdfs.write(f"/ingestion/avro/{self.topic_name}/{name}", data=value)


    def prune_parquet(self, parquet):
        """Converts avro to parquet"""
        return parquet


    def save_parquet(self):
       
        formatted = self.prune_parquet("")
        pass