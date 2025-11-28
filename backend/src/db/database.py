"""Database connection and session management with SQLAlchemy async engine."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from ..config.logging import get_logger
from ..config.settings import settings

logger = get_logger(__name__)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""

    pass


# Global async engine instance
_engine: AsyncEngine | None = None
_async_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    """Get or create the global async database engine.

    Returns:
        Configured AsyncEngine instance
    """
    global _engine

    if _engine is None:
        logger.info(
            "Creating database engine",
            database_url=str(settings.database_url).split("@")[-1],  # Hide credentials
            pool_size=5,
            max_overflow=10,
        )

        _engine = create_async_engine(
            str(settings.database_url),
            echo=settings.is_development,  # Log SQL in development
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,  # Verify connections before using
            pool_recycle=3600,  # Recycle connections after 1 hour
        )

    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Get or create the global async session factory.

    Returns:
        Configured async_sessionmaker instance
    """
    global _async_session_factory

    if _async_session_factory is None:
        engine = get_engine()
        _async_session_factory = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,  # Prevent lazy loading issues
            autoflush=False,  # Explicit control over flushing
            autocommit=False,
        )

    return _async_session_factory


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency function to get a database session.

    Yields:
        AsyncSession instance for database operations

    Example:
        ```python
        from fastapi import Depends
        from .db.database import get_session

        @app.get("/users")
        async def get_users(session: AsyncSession = Depends(get_session)):
            result = await session.execute(select(User))
            return result.scalars().all()
        ```
    """
    session_factory = get_session_factory()
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Context manager to get a database session outside of FastAPI dependencies.

    Yields:
        AsyncSession instance for database operations

    Example:
        ```python
        async with get_db_session() as session:
            result = await session.execute(select(User))
            users = result.scalars().all()
        ```
    """
    session_factory = get_session_factory()
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def dispose_engine() -> None:
    """Dispose of the database engine and close all connections.

    Call this during application shutdown.
    """
    global _engine, _async_session_factory

    if _engine is not None:
        logger.info("Disposing database engine")
        await _engine.dispose()
        _engine = None
        _async_session_factory = None
