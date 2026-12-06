from typing import AsyncGenerator, Optional
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from apps.api.app.core.config import get_settings


def get_async_engine(database_url: Optional[str] = None) -> AsyncEngine:
    settings = get_settings()
    url = database_url or settings.DATABASE_URL
    return create_async_engine(
        url,
        echo=(settings.ENVIRONMENT == "development" and settings.LOG_LEVEL == "DEBUG"),
        future=True,
    )


# Default engine and sessionmaker
default_engine = get_async_engine()
async_session_factory = async_sessionmaker(
    bind=default_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that yields an async database session per request."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
