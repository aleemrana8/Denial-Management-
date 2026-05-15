"""Async SQLAlchemy session factory — supports SQL Server and SQLite fallback."""
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

# Determine database URL
USE_SQLITE = os.getenv("USE_SQLITE", "true").lower() == "true"

if USE_SQLITE:
    # Local development with SQLite (no SQL Server required)
    DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
    os.makedirs(DB_DIR, exist_ok=True)
    ASYNC_DB_URL = f"sqlite+aiosqlite:///{os.path.join(DB_DIR, 'denial_management.db')}"
    engine = create_async_engine(
        ASYNC_DB_URL,
        echo=settings.DEBUG,
        connect_args={"check_same_thread": False},
    )
else:
    # Production with SQL Server
    ASYNC_DB_URL = settings.DATABASE_URL.replace("mssql+pyodbc", "mssql+aioodbc")
    engine = create_async_engine(
        ASYNC_DB_URL,
        echo=settings.DEBUG,
        pool_size=20,
        max_overflow=10,
        pool_pre_ping=True,
        pool_recycle=3600,
    )

async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
