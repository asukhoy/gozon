import asyncio
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from db import Outbox, session_factory, OrderStatus
from kafka_client import KafkaProducer


async def process_outbox():
    producer = KafkaProducer()
    await producer.start()

    while True:
        try:
            async with session_factory() as db_session:
                query = select(Outbox).where(Outbox.sent == False).limit(10)
                result = await db_session.execute(query)
                messages = result.scalars().all()

                if not messages:
                    await asyncio.sleep(1)
                    continue

                for message in messages:
                    try:
                        event_payload = message.data
                        event_payload['order_id'] = str(message.order_id)
                        if message.status == OrderStatus.CANCELLED:
                            await producer.send('orders.cancelled',
                                                event_payload)
                        else:
                            await producer.send('orders.finished',
                                                event_payload)

                        message.sent = True

                    except Exception as e:
                        print(e)
                        continue
                try:
                    await db_session.commit()
                except SQLAlchemyError as e:
                    print(e)
                    await db_session.rollback()

        except Exception as e:
            print(e)
            await asyncio.sleep(5)

    await producer.stop()
