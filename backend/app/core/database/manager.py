"""Async PostgreSQL database manager."""

from __future__ import annotations

import asyncio
import socket
import ssl
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from time import perf_counter
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import structlog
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

logger = structlog.get_logger(__name__)


def _strip_ssl_query_params(database_url: str) -> str:
    """Remove libpq-style ssl query params unsupported by asyncpg URL parsing."""

    parsed = urlparse(database_url)
    if not parsed.query:
        return database_url
    kept = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=True)
        if k.lower() not in {"ssl", "sslmode"}
    ]
    return urlunparse(parsed._replace(query=urlencode(kept)))


def _prefer_ipv4_host(hostname: str) -> str | None:
    """Return an IPv4 literal for hostname if one exists (many PaaS lack IPv6 egress)."""
    if not hostname:
        return None
    try:
        infos = socket.getaddrinfo(hostname, None, socket.AF_INET, socket.SOCK_STREAM)
    except OSError:
        return None
    for info in infos:
        addr = info[4][0]
        if ":" not in addr:
            return addr
    return None


def _host_has_only_ipv6(hostname: str) -> bool:
    try:
        infos = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
    except OSError:
        return False
    families = {info[0] for info in infos}
    return socket.AF_INET6 in families and socket.AF_INET not in families


def _build_asyncpg_connect_args(ssl_mode: str, *, server_hostname: str | None = None) -> dict[str, Any]:
    """Map SMARTBUY_DATABASE_SSL_MODE to asyncpg connect args."""

    mode = (ssl_mode or "require").strip().lower()
    args: dict[str, Any] = {
        # Fail faster on dead routes instead of hanging deploy healthchecks
        "timeout": 10,
        "command_timeout": 30,
        # PgBouncer (transaction/statement pooling on Supabase port 6543) does not support
        # prepared statements across connections. Setting cache sizes to 0 prevents
        # asyncpg DuplicatePreparedStatementError.
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
    }
    if mode in {"disable", "false", "0", "off"}:
        return args
    if mode in {"verify-full", "verify-ca"}:
        ctx = ssl.create_default_context()
        args["ssl"] = ctx
        if server_hostname:
            args["server_settings"] = {}  # placeholder; SNI via ssl
        return args
    # require / prefer / allow — encrypt without strict MITM chain verify
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    args["ssl"] = ctx
    return args


class DatabaseManager:
    """Owns SQLAlchemy async engine and session lifecycle."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None
        self._connected = False
        self._last_error: str | None = None

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def last_error(self) -> str | None:
        return self._last_error

    def _build_engine_url_and_args(self) -> tuple[str, dict[str, Any]]:
        raw_url = self._settings.database_url
        if "sqlite" in raw_url:
            return raw_url, {}

        database_url = _strip_ssl_query_params(raw_url)
        parsed = urlparse(database_url)
        hostname = parsed.hostname or ""
        server_hostname = hostname

        # Supabase direct db.*.supabase.co is often IPv6-only. Many cloud hosts
        # (including FastAPI Cloud) have no IPv6 egress → Errno 101.
        if hostname and _host_has_only_ipv6(hostname):
            ipv4 = _prefer_ipv4_host(hostname)
            if ipv4 is None:
                self._last_error = (
                    f"Database host {hostname} resolves to IPv6 only and this "
                    "runtime cannot reach IPv6. Use the Supabase connection "
                    "pooler URL (port 6543, host *.pooler.supabase.com) which "
                    "provides IPv4, or enable IPv6 egress on the platform."
                )
                logger.error("database_ipv6_only_host", host=hostname, hint=self._last_error)
            else:
                # Rewrite host to IPv4 literal while keeping SSL hostname via connect args is limited;
                # for require+CERT_NONE this is fine.
                netloc = parsed.netloc
                if "@" in netloc:
                    auth, hostpart = netloc.rsplit("@", 1)
                    port = f":{parsed.port}" if parsed.port else ""
                    netloc = f"{auth}@{ipv4}{port}"
                else:
                    port = f":{parsed.port}" if parsed.port else ""
                    netloc = f"{ipv4}{port}"
                database_url = urlunparse(parsed._replace(netloc=netloc))
                logger.info("database_using_ipv4_literal", host=hostname, ipv4=ipv4)

        connect_args = _build_asyncpg_connect_args(
            self._settings.database_ssl_mode,
            server_hostname=server_hostname,
        )
        return database_url, connect_args

    @property
    def engine(self) -> AsyncEngine:
        """Return a lazily initialized async SQLAlchemy engine."""

        if self._engine is None:
            database_url, connect_args = self._build_engine_url_and_args()
            if "sqlite" in database_url:
                self._engine = create_async_engine(database_url, pool_pre_ping=True)
            else:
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
        """Initialize the database engine and verify connectivity."""

        _ = self.engine
        try:
            async with asyncio.timeout(self._settings.health_check_timeout_seconds + 10):
                async with self.engine.connect() as connection:
                    await connection.execute(text("SELECT 1"))
            self._connected = True
            self._last_error = None
            logger.info("database_connected")
        except Exception as exc:
            self._connected = False
            msg = str(exc)
            if self._last_error and "IPv6" in self._last_error:
                msg = f"{self._last_error} Underlying error: {exc}"
            self._last_error = msg
            logger.error("database_connect_failed", error=msg)
            raise ConnectionError(msg) from exc

    async def close(self) -> None:
        """Dispose database resources."""

        if self._engine is not None:
            await self._engine.dispose()
        self._engine = None
        self._session_factory = None
        self._connected = False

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
            self._connected = True
            return DependencyHealth(
                status=ServiceStatus.HEALTHY,
                latency_ms=(perf_counter() - started_at) * 1000,
            )
        except Exception as exc:
            self._connected = False
            details: dict[str, Any] = {"error": str(exc)}
            if self._last_error:
                details["hint"] = self._last_error
            return DependencyHealth(
                status=ServiceStatus.UNHEALTHY,
                latency_ms=(perf_counter() - started_at) * 1000,
                details=details,
            )
