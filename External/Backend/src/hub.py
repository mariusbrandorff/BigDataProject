import json
from asyncio import Queue
from dataclasses import dataclass

from kafka import KafkaConsumer
from kafka.structs import TopicPartition
from kafka.consumer.fetcher import ConsumerRecord
import msgspec

@dataclass
class HubMessage:
    topic: str
    partition: int
    offset: int
    key: bytes | None
    value: bytes


class Hub:
    bootstrap_servers: str
    topics: list[str]  # Maybe not necesarily 'topics' but more what ingestion
    queues: list[Queue[HubMessage]]
    latest_volatility: dict[tuple[str, str], bytes]

    def __init__(
        self,
        bootstrap_servers: str,
        topics: list[str] | None = None,
    ) -> None:
        self.bootstrap_servers = bootstrap_servers
        self.topics = topics or ["biquote", "tcgdex", "openskin"]
        self.queues = []
        self.latest_volatility = {}

    def subscribe(self) -> Queue[HubMessage]:
        queue = Queue()
        self.queues.append(queue)
        return queue

    def get_latest_volatility(
        self,
        topics: list[str],
        asset_ids: list[str],
    ) -> list[bytes]:

        return [
            value
            for (topic, asset_id), value in self.latest_volatility.items()
            if topic in topics and asset_id in asset_ids
        ]

    async def run(self):
        parts = ["_out_parquet", "_out_volatility"]
        topics = [f"{topic}{part}" for topic in self.topics for part in parts]
        
        consumer = KafkaConsumer(
            *topics,
            bootstrap_servers=self.bootstrap_servers,
            auto_offset_reset="earliest",
            enable_auto_commit=False,
        )
        logged_assignment = False

        while True:
            batch: dict[TopicPartition, list[ConsumerRecord]] = consumer.poll(
                timeout_ms=1000
            )
            for topic_partition, messages in batch.items():
                for message in messages:
                    hub_message = HubMessage(
                        topic=topic_partition.topic,
                        partition=topic_partition.partition,
                        offset=message.offset,
                        key=message.key,
                        value=message.value,
                    )

                    if topic_partition.topic.endswith("_out_volatility"):
                        try:
                            prediction = msgspec.json.decode(message.value)

                            cache_key = (
                                topic_partition.topic,
                                prediction["id"],
                            )

                            self.latest_volatility[cache_key] = message.value

                        except Exception as e:
                            print(f"[HUB] Invalid volatility message: {e}", flush=True)

                    for queue in self.queues:
                        queue.put_nowait(hub_message)
