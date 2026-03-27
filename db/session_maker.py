from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base
from config import conn_string

Base = declarative_base()

engine = create_async_engine(
    conn_string,
    echo=True
)
session_factory = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    autocommit=False,
    class_=AsyncSession
)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    if engine:
        await engine.dispose()


async def get_db():
    if session_factory is None:
        await init_db()

    async with session_factory() as session:
        yield session
