import uuid
from sqlalchemy.exc import SQLAlchemyError
from db import session_factory, OrderStatus, Inbox


async def created_handler(message_handler: dict, topic: str):
    order_id = message_handler.get("order_id")

    if not order_id:
        return

    async with session_factory() as db_session:
        event_data = {
            k: v for k, v in message_handler.items()
            if k != 'order_id'
        }

        inbox = Inbox(
            order_id=uuid.UUID(order_id),
            status=OrderStatus.NEW,
            data=event_data
        )

        try:
            db_session.add(inbox)

            await db_session.commit()

        except SQLAlchemyError:
            await db_session.rollback()
