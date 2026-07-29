"""System Engine Control Service managing active status, Indian market hours, and single active trade focus."""

from datetime import UTC, datetime, timedelta
from typing import Optional
import structlog

from backend.app.core.redis.manager import RedisManager
from backend.app.shared.schemas.status import EngineStatusRead

logger = structlog.get_logger(__name__)

REDIS_ENGINE_KEY = "smartbuy:engine:state"
REDIS_ACTIVE_TRADE_KEY = "smartbuy:active_trade:lock"


class EngineControlService:
    """Manages system-wide trading engine status, market hours enforcer, and single active trade lock."""

    def __init__(self, redis_manager: Optional[RedisManager] = None) -> None:
        self._redis_manager = redis_manager
        self._is_started: bool = False
        self._engine_state: str = "STOPPED"
        self._started_at: Optional[str] = None
        self._started_by: Optional[str] = None

        # Active trade memory state
        self._active_symbol: Optional[str] = None
        self._active_correlation_id: Optional[str] = None

    @staticmethod
    def is_indian_market_hours() -> bool:
        """Check if current time is within Indian market hours (09:15 to 15:30 IST, Mon-Fri)."""
        # Convert UTC to IST (+5:30)
        utc_now = datetime.now(UTC)
        ist_now = utc_now + timedelta(hours=5, minutes=30)

        # Mon=0, Tue=1, Wed=2, Thu=3, Fri=4, Sat=5, Sun=6
        if ist_now.weekday() >= 5:
            return False

        ist_time = ist_now.time()
        market_open = datetime.strptime("09:15", "%H:%M").time()
        market_close = datetime.strptime("15:30", "%H:%M").time()

        return market_open <= ist_time <= market_close

    async def is_started(self) -> bool:
        """Check if trading engine is currently started by operator."""
        if self._redis_manager and self._redis_manager.client:
            try:
                val = await self._redis_manager.client.get(REDIS_ENGINE_KEY)
                if val:
                    data = val if isinstance(val, str) else val.decode()
                    return data.startswith("RUNNING")
            except Exception as exc:
                logger.warn("redis_engine_check_failed_fallback_memory", error=str(exc))

        return self._is_started

    async def has_active_position(self) -> bool:
        """Check if an active open position currently exists."""
        if self._redis_manager and self._redis_manager.client:
            try:
                val = await self._redis_manager.client.get(REDIS_ACTIVE_TRADE_KEY)
                if val:
                    return True
            except Exception:
                pass

        return self._active_symbol is not None

    async def set_active_position(self, symbol: str, correlation_id: str) -> None:
        """Set lock for an open active trade (pauses new opportunity scanning)."""
        self._active_symbol = symbol
        self._active_correlation_id = correlation_id

        if self._redis_manager and self._redis_manager.client:
            try:
                val = f"{symbol}|{correlation_id}"
                await self._redis_manager.client.set(REDIS_ACTIVE_TRADE_KEY, val)
            except Exception as exc:
                logger.warn("redis_set_active_trade_lock_failed", error=str(exc))

        logger.info(
            "active_trade_lock_acquired",
            symbol=symbol,
            correlation_id=correlation_id,
            scans_paused=True,
        )

    async def clear_active_position(self) -> None:
        """Clear active trade lock on position exit (resumes new opportunity scanning)."""
        symbol = self._active_symbol
        self._active_symbol = None
        self._active_correlation_id = None

        if self._redis_manager and self._redis_manager.client:
            try:
                await self._redis_manager.client.delete(REDIS_ACTIVE_TRADE_KEY)
            except Exception as exc:
                logger.warn("redis_clear_active_trade_lock_failed", error=str(exc))

        logger.info("active_trade_lock_released", previous_symbol=symbol, scans_resumed=True)

    async def can_scan_new_trades(self) -> bool:
        """Check if background scanners & signal creation can run.

        Requires:
        1. Engine is started by operator (is_started == True)
        2. Time is within Indian market hours (09:15 to 15:30 IST)
        3. NO active trade is currently open (has_active_position == False)
        """
        started = await self.is_started()
        in_market_hours = self.is_indian_market_hours()
        has_trade = await self.has_active_position()

        return started and in_market_hours and not has_trade

    async def get_status(self) -> EngineStatusRead:
        """Get current engine operational status."""
        is_started = await self.is_started()
        is_market = self.is_indian_market_hours()
        has_trade = await self.has_active_position()
        can_scan = await self.can_scan_new_trades()

        state = "RUNNING" if is_started else "STOPPED"
        return EngineStatusRead(
            is_started=is_started,
            engine_state=state,
            is_market_hours=is_market,
            has_active_trade=has_trade,
            can_scan_new_trades=can_scan,
            active_symbol=self._active_symbol,
            started_at=self._started_at,
            started_by=self._started_by,
        )

    async def start_engine(self, user_identifier: str = "Operator") -> EngineStatusRead:
        """Start trading OS engine workflow processing."""
        now_str = datetime.now(UTC).isoformat()
        self._is_started = True
        self._engine_state = "RUNNING"
        self._started_at = now_str
        self._started_by = user_identifier

        if self._redis_manager and self._redis_manager.client:
            try:
                val = f"RUNNING|{now_str}|{user_identifier}"
                await self._redis_manager.client.set(REDIS_ENGINE_KEY, val)
            except Exception as exc:
                logger.warn("redis_engine_start_set_failed", error=str(exc))

        logger.info(
            "trading_engine_started",
            started_by=user_identifier,
            started_at=now_str,
        )
        return await self.get_status()

    async def stop_engine(self) -> EngineStatusRead:
        """Stop trading OS engine workflow processing."""
        self._is_started = False
        self._engine_state = "STOPPED"
        self._started_at = None
        self._started_by = None

        if self._redis_manager and self._redis_manager.client:
            try:
                await self._redis_manager.client.delete(REDIS_ENGINE_KEY)
            except Exception as exc:
                logger.warn("redis_engine_stop_delete_failed", error=str(exc))

        logger.info("trading_engine_stopped")
        return await self.get_status()
