from kafka_client import KafkaConsumer
from finished_handler import finished_handler


async def consume():
    consumer = KafkaConsumer()
    await consumer.start(['orders.finished', 'orders.cancelled'])

    await consumer.consume(finished_handler)

    await consumer.stop()
