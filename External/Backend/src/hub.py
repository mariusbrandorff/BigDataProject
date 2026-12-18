from asyncio import Queue
from dataclasses import dataclass

from kafka import KafkaConsumer
from kafka.structs import TopicPartition
from kafka.consumer.fetcher import ConsumerRecord

@dataclass
class HubMessage:
    topic: str
    partition: int
    offset: int
    key: bytes | None
    value: bytes

class Hub:

    bootstrap_servers: str

    def __init__(self, bootstrap_servers: str) -> None:
        self.bootstrap_servers = bootstrap_servers

    queues: list[Queue[HubMessage]] = []

    def subscribe(self) -> Queue[HubMessage]:
        queue = Queue()
        self.queues.append(queue)
        return queue

    async def run(self):
        consumer = KafkaConsumer("biquote_out_parquet", "tcgdex_out_parquet", "openskin_out_parquet", bootstrap_servers=self.bootstrap_servers)

        while True:
            batch: dict[TopicPartition, list[ConsumerRecord]] = consumer.poll(timeout_ms=1000)
            for topic_partition, messages in batch.items():
                for message in messages:
                    hub_message = HubMessage(
                        topic=topic_partition.topic,
                        partition=topic_partition.partition,
                        offset=message.offset,
                        key=message.key,
                        value=message.value
                    )
                    for queue in self.queues:
                        queue.put_nowait(hub_message)