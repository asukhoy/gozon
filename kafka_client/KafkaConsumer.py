import json
from typing import List
from aiokafka import AIOKafkaConsumer
from config import settings


class KafkaConsumer:
    def __init__(self,
                 bootstrap_servers: str = settings.KAFKA_BOOTSTRAP_SERVERS,
                 group_id: str = "payment-service"):
        self.bootstrap_servers = bootstrap_servers
        self.group_id = group_id
        self.consumer = None
        self._running = False
        self._consuming_task = None

    async def start(self, topics: List[str]):
        self.consumer = AIOKafkaConsumer(
            *topics,
            bootstrap_servers=self.bootstrap_servers,
            group_id=self.group_id,
            auto_offset_reset='earliest',
            enable_auto_commit=False,
            value_deserializer=lambda v: json.loads(v.decode('utf-8')),
            key_deserializer=lambda v: v.decode('utf-8') if v else None,
            isolation_level="read_committed"
        )

        self.consumer.subscribe(topics=topics)

        await self.consumer.start()
        self._running = True
        print(f"Payment Kafka consumer started for topics: {topics}")

    async def consume(self, message_handler):
        if not self.consumer:
            raise RuntimeError("Consumer not started. Call start() first.")

        try:
            async for msg in self.consumer:
                if not self._running:
                    break

                try:
                    await message_handler(msg.value, msg.topic)
                    await self.consumer.commit()
                except Exception as e:
                    print(f"Error processing message: {e}")

        except Exception as e:
            print(f"Consumer error: {e}")

    async def stop(self):
        self._running = False
        if self.consumer:
            await self.consumer.stop()
            print("Payment Kafka consumer stopped")