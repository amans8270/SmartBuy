"""Async PostgreSQL database manager."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from time import perf_counter

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from backend.app.core.config.settings import Settings
from backend.app.core.constants.app import ServiceStatus
from backend.app.shared.schemas.health import DependencyHealth


class DatabaseManager:
    """Owns SQLAlchemy async engine and session lifecycle."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None

    @property
    def engine(self) -> AsyncEngine:
        """Return a lazily initialized async SQLAlchemy engine."""

        if self._engine is None:
            if "sqlite" in self._settings.database_url:
                self._engine = create_async_engine(
                    self._settings.database_url,
                    pool_pre_ping=True,
                )
            else:
                self._engine = create_async_engine(
                    self._settings.database_url,
                    pool_pre_ping=True,
                    pool_size=self._settings.database_pool_size,
                    max_overflow=self._settings.database_max_overflow,
                )
        return self._engine

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        """Return a lazily initialized session factory."""

        if self._session_factory is None:
            self._session_factory = async_sessionmaker(
                self.engine,
                expire_on_commit=False,
                autoflush=False,
            )
        return self._session_factory

    async def connect(self) -> None:
        """Initialize the database engine."""

        _ = self.engine

    async def close(self) -> None:
        """Dispose database resources."""

        if self._engine is not None:
            await self._engine.dispose()
        self._engine = None
        self._session_factory = None

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        """Yield a transaction-safe async session."""

        session = self.session_factory()
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

    async def health(self) -> DependencyHealth:
        """Run a lightweight database readiness probe."""

        started_at = perf_counter()
        try:
            async with asyncio.timeout(self._settings.health_check_timeout_seconds):
                async with self.engine.connect() as connection:
                    await connection.execute(text("SELECT 1"))
            return DependencyHealth(
                status=ServiceStatus.HEALTHY,
                latency_ms=(perf_counter() - started_at) * 1000,
            )
        except Exception as exc:
            return DependencyHealth(
                status=ServiceStatus.UNHEALTHY,
                latency_ms=(perf_counter() - started_at) * 1000,
                details={"error": str(exc)},
            )
