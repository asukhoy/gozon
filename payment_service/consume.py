from kafka_client import KafkaConsumer
from created_handler import created_handler


async def consume():
    consumer = KafkaConsumer()
    await consumer.start(['orders.created'])

    await consumer.consume(created_handler)

    await consumer.stop()
