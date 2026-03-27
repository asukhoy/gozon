import asyncio
import uuid
from sqlalchemy import select
from db import Inbox, User, session_factory, Outbox, OrderStatus


async def process_inbox():
    while True:
        try:
            async with session_factory() as db_session:
                async with db_session.begin():
                    query = select(Inbox).where(Inbox.sent == False).limit(10)
                    res = await db_session.execute(query)
                    messages = res.scalars().all()

                    if not messages:
                        await asyncio.sleep(1)
                        continue

                    for msg in messages:
                        try:
                            event_data = msg.data.copy() if isinstance(
                                msg.data, dict) else {}

                            if 'user_id' not in event_data:
                                msg.sent = True
                                continue

                            user_id = uuid.UUID(event_data['user_id'])
                            amount = event_data.get('amount', 0)

                            user = await db_session.get(User, user_id)

                            event_data['order_id'] = str(msg.order_id)

                            if not user:
                                outbox = Outbox(
                                    order_id = msg.order_id,
                                    status=OrderStatus.CANCELLED,
                                    data={
                                        'user_id': user_id,
                                        'amount': amount,
                                        'description': event_data['description']
                                    }
                                )
                                query = select(Outbox).where(
                                    Outbox.order_id == msg.order_id,
                                    Outbox.status == OrderStatus.CANCELLED
                                )
                                res = await db_session.execute(query)
                                outbox_db = res.scalars().first()
                                if outbox_db:
                                    continue

                                db_session.add(outbox)
                                msg.sent = True
                                continue

                            if user.amount < amount:
                                outbox = Outbox(
                                    order_id=msg.order_id,
                                    status=OrderStatus.CANCELLED,
                                    data={
                                        'user_id': user_id,
                                        'amount': amount,
                                        'description': event_data['description']
                                    }
                                )

                                query = select(Outbox).where(
                                    Outbox.order_id == msg.order_id,
                                    Outbox.status == OrderStatus.CANCELLED
                                )
                                res = await db_session.execute(query)
                                outbox_db = res.scalars().first()
                                if outbox_db:
                                    continue

                                db_session.add(outbox)
                                msg.sent = True
                                continue

                            outbox = Outbox(
                                order_id=msg.order_id,
                                status=OrderStatus.FINISHED,
                                data={
                                    'user_id': user_id,
                                    'amount': amount,
                                    'description': event_data['description']
                                }
                            )

                            query = select(Outbox).where(
                                Outbox.order_id == msg.order_id,
                                Outbox.status == OrderStatus.FINISHED
                            )
                            res = await db_session.execute(query)
                            outbox_db = res.scalars().first()
                            if outbox_db:
                                continue

                            user.amount -= amount
                            msg.sent = True
                            db_session.add(outbox)

                        except Exception:
                            pass
        except Exception:
            await asyncio.sleep(5)

