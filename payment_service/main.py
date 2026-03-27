import sys
import asyncio

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from fastapi import FastAPI, HTTPException, Depends, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError
from db import User, get_db, init_db, close_db
from request_models import DepositRequest
import uuid
from contextlib import asynccontextmanager
from consume import consume
from process_inbox import process_inbox
from process_outbox import process_outbox


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    consumer_task = asyncio.create_task(consume())

    worker_task = asyncio.create_task(process_inbox())

    outbox_task = asyncio.create_task(process_outbox())


    print("Payment Service Started")
    yield

    print("Payment Service Stopping...")
    consumer_task.cancel()
    worker_task.cancel()
    outbox_task.cancel()
    await asyncio.gather(consumer_task, worker_task,
                         outbox_task, return_exceptions=True)
    await close_db()


app = FastAPI(lifespan=lifespan)


@app.post("/accounts/create")
async def create_account(db_session: AsyncSession = Depends(get_db)):
    acc = User()
    db_session.add(acc)
    try:
        await db_session.commit()
    except SQLAlchemyError as e:
        await db_session.rollback()
    return {"user_id": acc.id, "amount": acc.amount}


@app.post("/accounts/deposit")
async def deposit(
    body: DepositRequest,
    db_session: AsyncSession = Depends(get_db)
):
    user_id = body.user_id
    amount = body.amount
    if amount <= 0:
        raise HTTPException(400, "Amount must be positive")


    try:
        acc = await db_session.get(User, user_id)
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail='database error')

    if not acc:
        raise HTTPException(status_code=404, detail='user not found')

    acc.amount += amount

    try:
        await db_session.commit()
    except SQLAlchemyError:
        await db_session.rollback()
        raise SQLAlchemyError(status_code=500, detail='database error')

    return {"user_id": user_id, "new_balance": acc.amount}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run('main:app', host="0.0.0.0", port=5002, reload=True,
    loop='asyncio')