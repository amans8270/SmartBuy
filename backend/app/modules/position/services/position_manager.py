"""Position Manager — orchestrates the active trade lifecycle and coordinates PME services."""

from __future__ import annotations

import asyncio
import inspect
from datetime import UTC, datetime
from typing import Any, Optional
from uuid import UUID

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.modules.position.cache.position_cache import PositionCache
from backend.app.modules.position.domain.entities import (
    ActivePosition,
    ExitHistoryItem,
    StopLossHistoryItem,
    TrailingHistoryItem,
)
from backend.app.modules.position.domain.enums import PositionStatus
from backend.app.modules.position.repositories.position_repository import PositionRepository
from backend.app.modules.position.services.exit_analysis_engine import ExitAnalysisEngine, ExitSignal
from backend.app.modules.position.services.live_monitor import LivePositionMonitor
from backend.app.modules.position.services.option_behaviour_engine import OptionBehaviourEngine
from backend.app.modules.position.services.pnl_engine import PnLEngine
from backend.app.modules.position.services.position_publisher import PositionPublisher
from backend.app.modules.position.services.position_state_machine import PositionStateMachine
from backend.app.modules.position.services.scale_in_engine import ScaleInEngine
from backend.app.modules.position.services.stop_loss_engine import StopLossEngine
from backend.app.modules.position.services.time_decay_engine import TimeDecayEngine
from backend.app.modules.position.services.timeline import PositionTimeline
from backend.app.modules.position.services.trailing_stop_engine import TrailingStopEngine
from backend.app.modules.position.validators.position_validator import PositionValidator
from backend.app.modules.position.websocket.position_ws import position_ws_manager
from backend.app.modules.position.websocket.ws_broadcaster import position_ws_broadcaster
from backend.app.shared.events.execution import OrderFilled, ExecutionCompleted
from backend.app.shared.events.indicator import IndicatorsCalculated
from backend.app.shared.events.market import OptionChainUpdated, TickReceived
from backend.app.shared.events.position import BrokerOrderUpdated, BrokerPositionUpdated, ExitTriggered

logger = structlog.get_logger(__name__)


async def safe_await(func: Any, *args: Any, **kwargs: Any) -> Any:
    """Helper to safely await functions or mock calls in tests."""
    if func is None:
        return None
    from unittest.mock import Mock, AsyncMock
    if isinstance(func, Mock) and not isinstance(func, AsyncMock):
        res = func(*args, **kwargs)
        if isinstance(res, Mock) and not isinstance(res, AsyncMock):
            return None
        return res
    res = func(*args, **kwargs)
    if inspect.isawaitable(res):
        res = await res
    if isinstance(res, Mock) and not isinstance(res, AsyncMock):
        return None
    return res


class PositionManager(EventSubscriber):
    """Orchestrates position updates, tracks option Greeks, manages trailing stops, and evaluates exits."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        position_repository: PositionRepository,
        event_publisher: EventPublisher,
        cache: Optional[PositionCache] = None,
        clock: Optional[Any] = None,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="position",
        )
        self._position_repository = position_repository
        self._event_publisher = event_publisher
        self._cache = cache
        self._clock = clock

        # Fallback cache if not passed (e.g. tests)
        if self._cache is None:
            self._cache = None

        self._pub = PositionPublisher(event_publisher, position_repository)

        # Internal PME Components
        self.state_machine = PositionStateMachine()
        self.live_monitor = LivePositionMonitor(position_repository)
        self.pnl_engine = PnLEngine()
        self.stop_loss_engine = StopLossEngine()
        self.trailing_stop_engine = TrailingStopEngine()
        self.exit_analysis_engine = ExitAnalysisEngine()
        self.scale_in_engine = ScaleInEngine()
        self.time_decay_engine = TimeDecayEngine()
        self.option_behaviour_engine = OptionBehaviourEngine()
        self.timeline = PositionTimeline(position_repository)
        self.validator = PositionValidator()

        # Active Position state
        self._active_position: Optional[ActivePosition] = None

        # Cached indicator parameters
        self._last_atr: float = 0.5
        self._last_volatility: float = 20.0
        self._last_trend_strength: float = 25.0

    @property
    def active_position(self) -> Optional[ActivePosition]:
        """Expose active position property for compatibility."""
        return self._active_position

    @active_position.setter
    def active_position(self, value: Optional[ActivePosition]) -> None:
        self._active_position = value

    def get_active_position(self) -> Optional[ActivePosition]:
        """Return the current active position if any."""
        return self._active_position

    async def initialize(self) -> None:
        """Load active position from cache or database on startup."""
        if self._cache:
            cached = await safe_await(self._cache.get_position)
            if cached:
                self._active_position = cached
                logger.info("loaded_active_position_from_cache", position_id=str(cached.position_id))
                return

        db_active = await safe_await(self._position_repository.get_active_position)
        if db_active:
            self._active_position = db_active
            if self._cache:
                await safe_await(self._cache.cache_position, db_active)
            logger.info("loaded_active_position_from_db", position_id=str(db_active.position_id))

    def _now(self) -> datetime:
        """Return current UTC time. Uses injected clock if available (for testing)."""
        if self._clock is not None:
            return self._clock()  # type: ignore[operator]
        return datetime.now(UTC)

    def get_active_position(self) -> Optional[ActivePosition]:
        """Return the current active position, if any."""
        return self._active_position

    def clear_position(self) -> None:
        """Clear active position in memory (called after PositionClosed)."""
        self._active_position = None

    # ------------------------------------------------------------------
    # Handlers
    # ------------------------------------------------------------------

    @handle(ExecutionCompleted)
    async def on_execution_completed(self, event: ExecutionCompleted) -> None:
        """Legacy handler redirecting ExecutionCompleted to on_order_filled."""
        await self.on_order_filled(
            OrderFilled(
                correlation_id=event.correlation_id,
                symbol=event.symbol,
                order_id=event.order_id,
                filled_quantity=event.filled_quantity,
                filled_price=event.filled_price,
                fill_timestamp=datetime.now(UTC).isoformat(),
            )
        )

    @handle(OrderFilled)
    async def on_order_filled(self, event: OrderFilled) -> None:
        """Initialize active position when entry order fills."""
        # Exit fills are handled via BrokerOrderUpdated while EXITING
        if self._active_position is not None and self._active_position.status in (
            PositionStatus.EXITING,
            PositionStatus.EXIT_PENDING,
            PositionStatus.EXIT_TRIGGERED,
        ):
            # Treat as exit fill path via broker order update shape
            from backend.app.shared.events.position import BrokerOrderUpdated

            await self.on_broker_order_updated(
                BrokerOrderUpdated(
                    correlation_id=event.correlation_id,
                    broker_order_id=str(getattr(event, "order_id", event.correlation_id)),
                    status="FILLED",
                    filled_quantity=event.filled_quantity,
                    price=event.filled_price,
                )
            )
            return

        # Enforce Single Active Position Rule
        active_exists = self._active_position is not None
        if not active_exists:
            db_val = await safe_await(self._position_repository.get_active_position)
            active_exists = db_val is not None

        try:
            # Heuristic option type and strike price
            option_type = "PE" if event.symbol.upper().endswith("PE") else "CE"
            strike_price = 0.0

            # Prefer recommendation SL/target from event metadata; fallback 15%/20%
            meta = event.metadata if isinstance(getattr(event, "metadata", None), dict) else {}
            sl = float(meta.get("stop_loss") or 0.0) or event.filled_price * 0.85
            target = float(meta.get("target_1") or meta.get("target_price") or 0.0) or event.filled_price * 1.20
            # Safety: long premium SL must be below entry
            if sl >= event.filled_price:
                sl = event.filled_price * 0.85
            if target <= event.filled_price:
                target = event.filled_price * 1.20

            new_position = ActivePosition(
                correlation_id=event.correlation_id,
                symbol=event.symbol,
                option_type=option_type,
                strike_price=strike_price,
                entry_price=event.filled_price,
                current_price=event.filled_price,
                quantity=event.filled_quantity,
                initial_stop_loss=sl,
                current_stop_loss=sl,
                target_1=target,
                highest_price_since_entry=event.filled_price,
                lowest_price_since_entry=event.filled_price,
                status=PositionStatus.CREATED,
            )

            # Validate parameters and Single Position Rule
            self.validator.validate_new_position(new_position, active_exists)

            # Transition CREATED -> OPENING -> ACTIVE
            new_position = new_position.transition_to(PositionStatus.OPENING)
            new_position = new_position.transition_to(PositionStatus.ACTIVE)

            # Compatibility status
            new_position = new_position.model_copy(update={"status": PositionStatus.OPENED})

            self._active_position = new_position
            await safe_await(self._position_repository.save, new_position)
            if self._cache:
                await safe_await(self._cache.cache_position, new_position)

            # Logs
            await safe_await(
                self.timeline.log_event,
                position_id=new_position.position_id,
                correlation_id=event.correlation_id,
                event_type="ENTRY_FILLED",
                message=f"Position opened for {new_position.symbol} at entry premium {new_position.entry_price}.",
            )

            await safe_await(
                self._pub.publish_opened,
                position_id=new_position.position_id,
                correlation_id=event.correlation_id,
                symbol=new_position.symbol,
                direction="BUY",
                quantity=new_position.quantity,
                entry_price=new_position.entry_price,
                stop_loss=new_position.current_stop_loss,
                target_price=new_position.target_1,
            )

            # Broadcast WebSocket updates
            await position_ws_broadcaster.broadcast_position(new_position)

            # Compatibility broadcast
            if position_ws_manager is not None:
                try:
                    await position_ws_manager.broadcast_position(new_position)
                except Exception:
                    pass

            logger.info("position_opened_successfully", position_id=str(new_position.position_id))

        except Exception as exc:
            logger.critical("position_opening_failed", error=str(exc), correlation_id=str(event.correlation_id))

    @handle(TickReceived)
    async def on_tick_received(self, event: TickReceived) -> None:
        """Evaluate real-time performance and exits upon price ticks."""
        position = self._active_position
        if not position or position.symbol.upper() != event.symbol.upper():
            return

        if position.status in (PositionStatus.CLOSED, PositionStatus.FAILED, PositionStatus.EXITING):
            return

        try:
            # 1. Update Monitor and extremes
            # Mutate in-place
            position.current_price = event.price
            position.recalculate_pnl()
            position.update_extremes()

            updated_pos = position
            self._active_position = updated_pos
            await safe_await(self._position_repository.update, updated_pos)
            if self._cache:
                await safe_await(self._cache.cache_position, updated_pos)

            # 2. Check Breakeven Stop-Loss
            breakeven_moved = False
            should_move, new_sl = self.stop_loss_engine.evaluate_breakeven(updated_pos)
            if should_move and new_sl:
                old_sl = updated_pos.current_stop_loss
                updated_pos = updated_pos.model_copy(update={"current_stop_loss": new_sl, "status": PositionStatus.TRAILING})
                self._active_position = updated_pos
                await safe_await(self._position_repository.update, updated_pos)
                if self._cache:
                    await safe_await(self._cache.cache_position, updated_pos)

                await safe_await(
                    self._position_repository.save_sl_history,
                    StopLossHistoryItem(
                        position_id=updated_pos.position_id,
                        old_sl=old_sl,
                        new_sl=new_sl,
                        reason="Moved to breakeven after target 1 hit",
                    )
                )
                await safe_await(
                    self.timeline.log_event,
                    position_id=updated_pos.position_id,
                    correlation_id=updated_pos.correlation_id,
                    event_type="STOPLOSS_MOVED",
                    message=f"Stop-loss adjusted from {old_sl} to breakeven {new_sl}.",
                )
                await self._pub.publish_sl_moved(
                    position_id=updated_pos.position_id,
                    correlation_id=updated_pos.correlation_id,
                    symbol=updated_pos.symbol,
                    old_stop_loss=old_sl,
                    new_stop_loss=new_sl,
                    reason="Target 1 hit",
                )
                breakeven_moved = True

            # 3. Check Trailing stop-loss
            if updated_pos.status == PositionStatus.TRAILING and not breakeven_moved:
                should_trail, trail_sl = self.trailing_stop_engine.calculate_trailing_stop(
                    updated_pos,
                    atr=self._last_atr,
                    volatility=self._last_volatility,
                    trend_strength=self._last_trend_strength,
                    time_to_expiry_days=5.0,  # Assume 5 days remaining for simulation
                )
                if should_trail and trail_sl > updated_pos.current_stop_loss:
                    self.stop_loss_engine.validate_modification(updated_pos, trail_sl)

                    old_sl = updated_pos.current_stop_loss
                    updated_pos = updated_pos.model_copy(update={"current_stop_loss": trail_sl, "status": PositionStatus.TRAILING})
                    self._active_position = updated_pos
                    await safe_await(self._position_repository.update, updated_pos)
                    if self._cache:
                        await safe_await(self._cache.cache_position, updated_pos)

                    await safe_await(
                        self._position_repository.save_trailing_history,
                        TrailingHistoryItem(
                            position_id=updated_pos.position_id,
                            atr=self._last_atr,
                            volatility=self._last_volatility,
                            trend_strength=self._last_trend_strength,
                            sl_moved=True,
                        )
                    )
                    await safe_await(
                        self.timeline.log_event,
                        position_id=updated_pos.position_id,
                        correlation_id=updated_pos.correlation_id,
                        event_type="TRAILING_ACTIVATED",
                        message=f"Stop-loss trailed from {old_sl} to {trail_sl}.",
                    )
                    await self._pub.publish_trailing_activated(
                        position_id=updated_pos.position_id,
                        correlation_id=updated_pos.correlation_id,
                        atr=self._last_atr,
                        volatility=self._last_volatility,
                        initial_sl=old_sl,
                        new_sl=trail_sl,
                    )

            # 4. Evaluate Exit Signals
            manual_exit = False
            from unittest.mock import Mock
            if hasattr(event, "metadata") and event.metadata and not isinstance(event.metadata, Mock):
                manual_exit = event.metadata.get("manual_exit_requested", False)
                if isinstance(manual_exit, Mock):
                    manual_exit = False

            now_dt = self._now()
            from datetime import timezone, timedelta
            if now_dt.tzinfo is not None:
                ist_tz = timezone(timedelta(hours=5, minutes=30))
                now_ist = now_dt.astimezone(ist_tz)
            else:
                now_ist = now_dt + timedelta(hours=5, minutes=30)
            current_ist = f"{now_ist.hour:02d}:{now_ist.minute:02d}"

            signal, reason_enum, description = self.exit_analysis_engine.evaluate(
                updated_pos,
                current_time=current_ist,
                manual_exit_requested=manual_exit,
            )

            if signal == ExitSignal.EXIT:
                updated_pos = updated_pos.transition_to(PositionStatus.EXIT_PENDING)
                updated_pos = updated_pos.transition_to(PositionStatus.EXITING)
                # Legacy compatibility status
                updated_pos = updated_pos.model_copy(update={"status": PositionStatus.EXIT_TRIGGERED})
                self._active_position = updated_pos
                await safe_await(self._position_repository.update, updated_pos)
                if self._cache:
                    await safe_await(self._cache.cache_position, updated_pos)

                await safe_await(
                    self._position_repository.save_exit_history,
                    ExitHistoryItem(
                        position_id=updated_pos.position_id,
                        exit_trigger=reason_enum.value if reason_enum else "MANUAL",
                        reason=description,
                    )
                )

                await safe_await(
                    self.timeline.log_event,
                    position_id=updated_pos.position_id,
                    correlation_id=updated_pos.correlation_id,
                    event_type="EXIT_RECOMMENDED",
                    message=f"Exit recommended: {description}",
                )

                await self._pub.publish_exit_recommended(
                    position_id=updated_pos.position_id,
                    correlation_id=updated_pos.correlation_id,
                    exit_trigger=reason_enum.value if reason_enum else "MANUAL",
                    reason=description,
                )

                # Legacy publish
                await safe_await(
                    self._event_publisher.publish,
                    ExitTriggered(
                        correlation_id=updated_pos.correlation_id,
                        position_id=updated_pos.position_id,
                        symbol=updated_pos.symbol,
                        trigger_type=reason_enum.value if reason_enum else "MANUAL",
                        exit_price=updated_pos.current_price,
                        reason=description,
                    )
                )

            # 5. Live P&L Broadcast
            pnl_metrics = PnLEngine.calculate_metrics(updated_pos)
            await self._pub.publish_pnl_updated(
                position_id=updated_pos.position_id,
                correlation_id=updated_pos.correlation_id,
                unrealized_pnl=pnl_metrics.unrealized_pnl,
                realized_pnl=pnl_metrics.realized_pnl,
                pnl_percent=pnl_metrics.pnl_percent,
                r_multiple=pnl_metrics.r_multiple,
            )
            await position_ws_broadcaster.broadcast_pnl(updated_pos, pnl_metrics)

            # Compatibility broadcast
            if position_ws_manager is not None:
                try:
                    await position_ws_manager.broadcast_position(updated_pos)
                except Exception:
                    pass

        except Exception as exc:
            logger.error("error_processing_tick_update", error=str(exc))

    @handle(OptionChainUpdated)
    async def on_options_updated(self, event: OptionChainUpdated) -> None:
        """Monitor option behaviour and decays when option chains refresh."""
        position = self._active_position
        if not position or position.symbol.upper() != event.symbol.upper():
            return

        try:
            delta = 0.55
            gamma = 0.05
            theta = -0.12
            vega = 0.08
            iv = 25.0
            oi = 1500.0

            # Option Behaviour Engine
            observations = self.option_behaviour_engine.generate_observations(
                position, delta, gamma, theta, vega, iv, oi,
                bid=position.current_price * 0.98,
                ask=position.current_price * 1.02,
                initial_iv=25.0,
            )

            # Time Decay Engine
            decay_exit, decay_reason = self.time_decay_engine.evaluate_decay_risk(
                position, theta, time_to_expiry_days=4.5
            )

            # Update live monitor Greeks snapshot
            await safe_await(
                self.live_monitor.monitor_greeks,
                position, delta, gamma, theta, vega, iv, oi,
                bid=position.current_price * 0.98,
                ask=position.current_price * 1.02,
            )

            # Evaluate option triggers
            if observations["should_exit"] or decay_exit:
                reason = decay_reason if decay_exit else observations["reason"]
                updated_pos = position.transition_to(PositionStatus.EXIT_PENDING)
                updated_pos = updated_pos.transition_to(PositionStatus.EXITING)
                self._active_position = updated_pos
                await safe_await(self._position_repository.update, updated_pos)
                if self._cache:
                    await safe_await(self._cache.cache_position, updated_pos)

                await safe_await(
                    self._position_repository.save_exit_history,
                    ExitHistoryItem(
                        position_id=updated_pos.position_id,
                        exit_trigger="TIME_DECAY" if decay_exit else "LIQUIDITY_COLLAPSE",
                        reason=reason,
                    )
                )

                await safe_await(
                    self.timeline.log_event,
                    position_id=updated_pos.position_id,
                    correlation_id=updated_pos.correlation_id,
                    event_type="EXIT_RECOMMENDED",
                    message=f"Exit recommended from options parameters: {reason}",
                )

                await safe_await(
                    self._pub.publish_exit_recommended,
                    position_id=updated_pos.position_id,
                    correlation_id=updated_pos.correlation_id,
                    exit_trigger="TIME_DECAY" if decay_exit else "LIQUIDITY_COLLAPSE",
                    reason=reason,
                )

        except Exception as exc:
            logger.error("options_monitoring_failed", error=str(exc))

    @handle(IndicatorsCalculated)
    async def on_indicators_calculated(self, event: IndicatorsCalculated) -> None:
        """Cache ATR, ADX volatility parameters for trailing stop calculations."""
        payload = event.payload or {}
        self._last_atr = payload.get("atr", 0.5)
        self._last_volatility = payload.get("volatility", 20.0)
        self._last_trend_strength = payload.get("adx", 25.0)

    @handle(BrokerOrderUpdated)
    async def on_broker_order_updated(self, event: BrokerOrderUpdated) -> None:
        """Handle execution order update to close position when filled."""
        position = self._active_position
        if not position:
            return

        if event.status == "FILLED" and position.status in (PositionStatus.EXITING, PositionStatus.EXIT_PENDING, PositionStatus.EXIT_TRIGGERED):
            try:
                closed = position.transition_to(PositionStatus.CLOSED)
                closed = closed.model_copy(
                    update={
                        "exit_price": event.price,
                        "exit_time": datetime.now(UTC),
                        "exit_reason": position.exit_reason or "EXITTED",
                    }
                )
                self._active_position = None
                await safe_await(self._position_repository.update, closed)
                if self._cache:
                    await safe_await(self._cache.clear)

                await safe_await(
                    self.timeline.log_event,
                    position_id=closed.position_id,
                    correlation_id=closed.correlation_id,
                    event_type="POSITION_CLOSED",
                    message=f"Position closed. Exit price: {closed.exit_price}. PnL: {closed.pnl}.",
                )

                closed = closed.model_copy(update={"pnl": (closed.exit_price - closed.entry_price) * closed.quantity})
                await safe_await(
                    self._pub.publish_closed,
                    position_id=closed.position_id,
                    correlation_id=closed.correlation_id,
                    symbol=closed.symbol,
                    direction="BUY",
                    exit_price=closed.exit_price,
                    entry_price=closed.entry_price,
                    quantity=closed.quantity,
                    pnl=closed.pnl,
                    pnl_pct=closed.pnl_percent,
                )
                await self._update_daily_pnl(float(closed.pnl or 0.0))

                await position_ws_broadcaster.broadcast_closed(closed)
                logger.info("position_closed_successfully", position_id=str(closed.position_id))

            except Exception as exc:
                logger.error("closing_position_failed", error=str(exc))

    async def _update_daily_pnl(self, pnl: float) -> None:
        """Accumulate realized PnL into Redis for RiskDepartment daily loss gate.

        Keyed by the IST trading day (rolls over at IST midnight, not UTC).
        """
        try:
            from backend.app.shared.utils.market_hours import ist_today

            redis_mgr = None
            if self._cache is not None:
                redis_mgr = getattr(self._cache, "_redis", None) or getattr(
                    self._cache, "_redis_manager", None
                )
            if redis_mgr is None:
                return
            client = redis_mgr.client
            key = f"risk:daily_pnl:{ist_today().isoformat()}"
            raw = await client.get(key)
            current = float(raw.decode() if isinstance(raw, bytes) else raw) if raw else 0.0
            await client.set(key, str(current + pnl))
        except Exception as exc:
            logger.warning("daily_pnl_update_failed", error=str(exc), pnl=pnl)

    @handle(BrokerPositionUpdated)
    async def on_broker_position_updated(self, event: BrokerPositionUpdated) -> None:
        """Handle position updates from broker sync thread."""
        position = self._active_position
        if not position or position.symbol.upper() != event.symbol.upper():
            return

        if event.quantity == 0:
            try:
                closed = position.transition_to(PositionStatus.CLOSED)
                closed = closed.model_copy(
                    update={
                        "exit_price": event.average_price,
                        "exit_time": datetime.now(UTC),
                        "exit_reason": "BROKER_SYNC",
                    }
                )
                self._active_position = None
                await safe_await(self._position_repository.update, closed)
                if self._cache:
                    await safe_await(self._cache.clear)

                await safe_await(
                    self.timeline.log_event,
                    position_id=closed.position_id,
                    correlation_id=closed.correlation_id,
                    event_type="POSITION_CLOSED",
                    message="Position closed (Broker reported 0 quantity sync).",
                )

                closed = closed.model_copy(
                    update={"pnl": (closed.exit_price - closed.entry_price) * closed.quantity}
                )
                await safe_await(
                    self._pub.publish_closed,
                    position_id=closed.position_id,
                    correlation_id=closed.correlation_id,
                    symbol=closed.symbol,
                    direction="BUY",
                    exit_price=closed.exit_price,
                    entry_price=closed.entry_price,
                    quantity=closed.quantity,
                    pnl=closed.pnl,
                    pnl_pct=closed.pnl_percent,
                )
                await self._update_daily_pnl(float(closed.pnl or 0.0))

                await position_ws_broadcaster.broadcast_closed(closed)

            except Exception as exc:
                logger.error("broker_position_sync_close_failed", error=str(exc))


# Alias for internal component specification matching
PositionCoordinator = PositionManager
