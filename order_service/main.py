import sys
import asyncio

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from fastapi import FastAPI, Depends, HTTPException, Form, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession
import sqlalchemy
from sqlalchemy.exc import SQLAlchemyError
import uuid
from contextlib import asynccontextmanager

from db import Order, Outbox, get_db, OrderStatus, User, init_db, close_db
from process_outbox import process_outbox
from consume import consume
from request_models import CreateRequest


@asynccontextmanager
async def lifespan(app: FastAPI):
    outbox_task = asyncio.create_task(process_outbox())
    consumer_task = asyncio.create_task(consume())

    print("Background tasks started")

    yield

    print("Stopping background tasks...")

    outbox_task.cancel()
    consumer_task.cancel()

    await asyncio.gather(outbox_task, consumer_task, return_exceptions=True)
    await close_db()

app = FastAPI(lifespan=lifespan)

@app.get("/orders/{user_id}")
async def get_orders(
        user_id: uuid.UUID = Path(...),
        db_session: AsyncSession = Depends(get_db)
):
    try:
        query = sqlalchemy.select(Order).where(Order.user_id == user_id)
        res = await db_session.execute(query)
        orders = res.scalars().all()
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail='database error')

    # if not orders:
    #     raise HTTPException(status_code=404, detail='orders not found')

    return [{
        'id': order.id,
        'user_id': order.user_id,
        'amount': order.amount,
        'description': order.description,
        'status': order.status
    } for order in orders]

@app.get("/orders/{order_id}/status")
async def get_status(
        order_id: uuid.UUID = Path(...),
        db_session: AsyncSession = Depends(get_db)
):
    try:
        query = sqlalchemy.select(Order).where(Order.id == order_id)
        res = await db_session.execute(query)
        order = res.scalars().first()
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail='database error')

    if not order:
        raise HTTPException(status_code=404, detail='order not found')

    return {'status': order.status}

async def check_user_exists(db_session: AsyncSession, user_id: uuid.UUID) -> bool:
    user = await db_session.get(User, user_id)
    return user is not None

@app.post("/orders/create")
async def create_order(
        body: CreateRequest,
        db_session: AsyncSession = Depends(get_db)
):
    user_id = body.user_id
    amount = body.amount
    description = body.description
    if amount < 0:
        raise HTTPException(status_code=400, detail='amount cannot be negative')

    flag = await check_user_exists(db_session, user_id)

    if not flag:
        raise HTTPException(status_code=404, detail='user not found')

    order = Order(
        user_id=user_id,
        amount=amount,
        description=description,
        status=OrderStatus.NEW
    )

    db_session.add(order)
    await db_session.flush()

    outbox = Outbox(
        order_id=order.id,
        status=order.status,
        data={
            'user_id': order.user_id,
            'amount': order.amount,
            'description': order.description
        }
    )

    try:
        query = sqlalchemy.select(Outbox).where(
            Outbox.order_id == order.id,
            Outbox.status == OrderStatus.NEW
        )
        res = await db_session.execute(query)
        outbox_db = res.scalars().first()
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail='database error')

    if outbox_db:
        return {'order_id': order.id}

    db_session.add(outbox)
    try:
        await db_session.commit()
    except SQLAlchemyError:
        await db_session.rollback()
        raise HTTPException(status_code=500, detail='database error1')

    return {'order_id': order.id}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run('main:app', host="0.0.0.0", port=5001, reload=True,
                loop='asyncio')
