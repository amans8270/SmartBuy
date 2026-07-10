"""Position Manager — orchestrates the active trade lifecycle."""

from datetime import UTC, datetime
from typing import Optional
from uuid import UUID

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.enums import PositionStatus
from backend.app.modules.position.repositories.position_repository import PositionRepository
from backend.app.modules.position.services.exit_manager import ExitManager
from backend.app.modules.position.services.stop_loss_manager import StopLossManager
from backend.app.shared.events.execution import ExecutionCompleted
from backend.app.shared.events.market import TickReceived
from backend.app.shared.events.position import (
    ExitTriggered,
    PositionOpened,
    StopLossMoved,
)

logger = structlog.get_logger(__name__)


class PositionManager(EventSubscriber):
    """Manages the single active position lifecycle."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        position_repository: PositionRepository,
        event_publisher: EventPublisher,
        ws_broadcaster: Optional[object] = None,
        clock: Optional[object] = None,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="position",
        )
        self._position_repository = position_repository
        self._event_publisher = event_publisher
        self._ws_broadcaster = ws_broadcaster
        self._clock = clock  # Injectable clock for testing time-based exits

        self._stop_loss_manager = StopLossManager()
        self._exit_manager = ExitManager()

        # Single active position in memory
        self.active_position: Optional[ActivePosition] = None

    def _now(self) -> datetime:
        """Return current UTC time. Uses injected clock if available (for testing)."""
        if self._clock is not None:
            return self._clock()  # type: ignore[operator]
        return datetime.now(UTC)

    @handle(ExecutionCompleted)
    async def on_execution_completed(self, event: ExecutionCompleted) -> None:
        """Initialize a new active position after execution."""
        correlation_id = event.correlation_id

        # CRITICAL: Single position enforcement
        if self.active_position is not None:
            logger.critical(
                "position_already_exists",
                existing_position_id=str(self.active_position.position_id),
                new_correlation_id=str(correlation_id),
            )
            return

        logger.info(
            "execution_completed_received_by_position",
            correlation_id=str(correlation_id),
            symbol=event.symbol,
            filled_price=event.filled_price,
            filled_quantity=event.filled_quantity,
        )

        # Determine option type from direction (e.g., "BUY" -> needs context)
        # For now, default to CE. The recommendation's option_type should ideally
        # be on the ExecutionCompleted event. We'll use symbol suffix heuristic.
        option_type = "PE" if event.symbol.upper().endswith("PE") else "CE"

        # We need stop_loss and target from the recommendation context.
        # These should be passed through the event chain. For now, use
        # the risk assessment or recommendation data.
        # The ExecutionRequested event has stop_loss, so we'll need to
        # store it. For the MVP, we use sensible defaults that the
        # Governor/workflow context should provide.
        # TODO: Enrich ExecutionCompleted with stop_loss/target from workflow context.
        stop_loss = event.filled_price * 0.85  # 15% default SL
        target_1 = event.filled_price * 1.15

        position = ActivePosition(
            correlation_id=correlation_id,
            symbol=event.symbol,
            option_type=option_type, # type: ignore[arg-type]
            strike_price=0.0,  # Will be enriched from workflow context
            entry_price=event.filled_price,
            current_price=event.filled_price,
            quantity=event.filled_quantity,
            initial_stop_loss=stop_loss,
            current_stop_loss=stop_loss,
            target_1=target_1,
            highest_price_since_entry=event.filled_price,
            lowest_price_since_entry=event.filled_price,
        )

        self.active_position = position

        # Persist to DB
        await self._position_repository.save(position)

        # Publish PositionOpened event
        opened_event = PositionOpened(
            correlation_id=correlation_id,
            position_id=position.position_id,
            symbol=position.symbol,
            direction="BUY",
            quantity=position.quantity,
            entry_price=position.entry_price,
            stop_loss=position.current_stop_loss,
            target_price=position.target_1,
        )
        await self._event_publisher.publish(opened_event)

        logger.info(
            "position_opened",
            position_id=str(position.position_id),
            correlation_id=str(correlation_id),
            symbol=position.symbol,
            entry_price=position.entry_price,
            quantity=position.quantity,
        )

    @handle(TickReceived)
    async def on_tick_received(self, event: TickReceived) -> None:
        """Process a market tick for the active position."""
        if self.active_position is None:
            return

        # Ignore ticks for different symbols
        if event.symbol.upper() != self.active_position.symbol.upper():
            return

        # Skip if position already triggered exit
        if self.active_position.status in (
            PositionStatus.EXIT_TRIGGERED,
            PositionStatus.CLOSED,
            PositionStatus.FAILED,
        ):
            return

        position = self.active_position

        # 1. Update current price and recalculate P&L
        position.current_price = event.price
        position.recalculate_pnl()
        position.update_extremes()

        # 2. Check stop-loss trailing
        sl_moved, old_sl, new_sl = self._stop_loss_manager.evaluate_tick(position)
        if sl_moved and old_sl is not None and new_sl is not None:
            # Publish StopLossMoved event
            sl_event = StopLossMoved(
                correlation_id=position.correlation_id,
                position_id=position.position_id,
                symbol=position.symbol,
                old_stop_loss=old_sl,
                new_stop_loss=new_sl,
                reason="Target 1 hit, moving to breakeven",
            )
            await self._event_publisher.publish(sl_event)
            await self._position_repository.update(position)

        # 3. Check exit conditions
        current_time = self._now()
        should_exit, exit_reason = self._exit_manager.evaluate_exit(position, current_time)

        if should_exit and exit_reason is not None:
            position.status = PositionStatus.EXIT_TRIGGERED
            position.exit_price = position.current_price
            position.exit_time = current_time
            position.exit_reason = exit_reason.value

            # Publish ExitTriggered event
            exit_event = ExitTriggered(
                correlation_id=position.correlation_id,
                position_id=position.position_id,
                symbol=position.symbol,
                trigger_type=exit_reason.value,
                exit_price=position.current_price,
                reason=f"Exit triggered: {exit_reason.value}",
            )
            await self._event_publisher.publish(exit_event)

            await self._position_repository.update(position)

            logger.info(
                "position_exit_triggered",
                position_id=str(position.position_id),
                reason=exit_reason.value,
                exit_price=position.current_price,
                pnl=position.pnl,
            )

        # 4. Broadcast to WebSocket
        if self._ws_broadcaster is not None:
            try:
                await self._ws_broadcaster.broadcast_position(position)  # type: ignore[union-attr]
            except Exception as exc:
                logger.debug("ws_broadcast_failed", error=str(exc))

    def get_active_position(self) -> Optional[ActivePosition]:
        """Return the current active position, if any."""
        return self.active_position

    def clear_position(self) -> None:
        """Clear the active position (called after PositionClosed)."""
        self.active_position = None
