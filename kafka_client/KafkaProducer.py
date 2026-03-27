import json
from typing import Dict, Any
from aiokafka import AIOKafkaProducer
from aiokafka.errors import KafkaError
from config import settings


class KafkaProducer:
    def __init__(self, bootstrap_servers: str = settings.KAFKA_BOOTSTRAP_SERVERS):
        self.bootstrap_servers = bootstrap_servers
        self.producer = None

    async def start(self):
        self.producer = AIOKafkaProducer(
            bootstrap_servers=self.bootstrap_servers,
            acks='all',
            enable_idempotence=True,
            retry_backoff_ms=100
        )
        await self.producer.start()
        print('Payment Producer started')

    async def stop(self):
        if self.producer:
            await self.producer.stop()
            print('Payment Producer stopped')

    async def send(self, topic: str, data: Dict[str, Any]):
        try:
            key_bytes = str(data['order_id']).encode('utf-8')
            value_bytes = json.dumps(data).encode('utf-8')

            metadata = await self.producer.send_and_wait(
                topic=topic,
                key=key_bytes,
                value=value_bytes
            )

            print(f'Payment Producer: Message delivered to {metadata.topic} '
                  f'[{metadata.partition}] offset {metadata.offset}')

        except KafkaError as e:
            print(f"Payment Producer: Message delivery failed: {e}")
            raise
