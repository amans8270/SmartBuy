"""Async PostgreSQL database manager."""

import asyncio
import ssl
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from time import perf_counter
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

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


def _strip_ssl_query_params(database_url: str) -> str:
    """Remove libpq-style ssl query params unsupported by asyncpg URL parsing."""

    parsed = urlparse(database_url)
    if not parsed.query:
        return database_url
    kept = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True) if k.lower() not in {"ssl", "sslmode"}]
    return urlunparse(parsed._replace(query=urlencode(kept)))


def _build_asyncpg_connect_args(ssl_mode: str) -> dict[str, Any]:
    """Map SMARTBUY_DATABASE_SSL_MODE to asyncpg connect args."""

    mode = (ssl_mode or "require").strip().lower()
    if mode in {"disable", "false", "0", "off"}:
        return {}
    if mode in {"verify-full", "verify-ca"}:
        return {"ssl": ssl.create_default_context()}
    # require / prefer / allow — encrypt without strict corporate MITM chain verify
    # (common with some Supabase / proxy CA setups on Windows)
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return {"ssl": ctx}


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
                database_url = _strip_ssl_query_params(self._settings.database_url)
                connect_args = _build_asyncpg_connect_args(self._settings.database_ssl_mode)
                self._engine = create_async_engine(
                    database_url,
                    pool_pre_ping=True,
                    pool_size=self._settings.database_pool_size,
                    max_overflow=self._settings.database_max_overflow,
                    connect_args=connect_args,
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
