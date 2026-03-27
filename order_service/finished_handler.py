import uuid
from sqlalchemy.exc import SQLAlchemyError
from db import Order, session_factory, OrderStatus


async def finished_handler(message_handler: dict, topic: str):
    order_id_str = message_handler.get("order_id")
    if not order_id_str:
        return

    async with session_factory() as db_session:
        try:
            order_uuid = uuid.UUID(order_id_str)

            order = await db_session.get(Order, order_uuid)

            if not order:
                return

            if topic == 'orders.finished':
                order.status = OrderStatus.FINISHED
            else:
                order.status = OrderStatus.CANCELLED
            await db_session.commit()

        except ValueError:
            pass
        except SQLAlchemyError:
            await db_session.rollback()
