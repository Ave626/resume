from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker

class Base(DeclarativeBase):
    pass

engine = create_async_engine("postgresql+asyncpg://nocturne:nocturne@localhost:5433/nocturne_billing")

session_factory = async_sessionmaker(engine,expire_on_commit=False)

