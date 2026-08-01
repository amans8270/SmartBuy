"""AI Position Department coordinator (cognitive overlay)."""

import time
from datetime import UTC, datetime
from typing import Callable, Optional
import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.modules.ai.position.domain.entities import PositionSnapshot
from backend.app.modules.ai.position.domain.enums import ExitAction
from backend.app.modules.ai.position.events import ExitRecommended
from backend.app.modules.ai.position.repositories.exit_recommendation_repository import ExitRecommendationRepository
from backend.app.modules.ai.position.services.exit_engine import ExitEngine
from backend.app.modules.ai.position.services.timeline_manager import TimelineManager
from backend.app.modules.position.services.position_manager import PositionManager
from backend.app.shared.events.market import TickReceived
from backend.app.shared.events.position import PositionClosed

logger = structlog.get_logger(__name__)


class PositionCoordinator(EventSubscriber):
    """Orchestrates real-time position monitoring via cognitive AI overlay."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        position_manager: PositionManager,
        exit_engine: ExitEngine,
        exit_rec_repository: ExitRecommendationRepository,
        event_publisher: EventPublisher,
        clock: Optional[Callable[[], float]] = None,
        datetime_clock: Optional[Callable[[], datetime]] = None,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="ai_position",
        )
        self._position_manager = position_manager
        self._exit_engine = exit_engine
        self._exit_rec_repository = exit_rec_repository
        self._event_publisher = event_publisher
        self._clock = clock or time.monotonic
        self._datetime_clock = datetime_clock or (lambda: datetime.now(UTC))

        self._timeline_manager = TimelineManager()

        # Config settings
        self._throttle_seconds = settings.ai_position_tick_throttle_seconds
        self._eval_interval_seconds = settings.ai_position_eval_interval_seconds

        # Time tracking in monotonic seconds. Both must exist before the
        # first tick — previously these were referenced before assignment,
        # raising AttributeError on the live tick hot path.
        self._last_tick_processed_at: float = 0.0
        self._last_eval_at: float = 0.0

    def get_active_position(self):
        """Delegate active position query to position manager."""
        if hasattr(self._position_manager, "get_active_position"):
            return self._position_manager.get_active_position()
        return getattr(self._position_manager, "_active_position", None)

    @handle(TickReceived)
    async def on_tick_received(self, event: TickReceived) -> None:
        """Process tick data, buffer in TimelineManager, and run throttled LLM evaluations."""
        now_monotonic = self._clock()

        # 1. Apply tick throttle
        if now_monotonic - self._last_tick_processed_at < self._throttle_seconds:
            return

        # 2. Retrieve active position
        active_position = self._position_manager.get_active_position()
        if active_position is None:
            return

        # 3. Symbol filtering
        if event.symbol.upper() != active_position.symbol.upper():
            return

        # 4. Record tick in buffer
        now_datetime = self._datetime_clock()
        self._timeline_manager.record_tick(now_datetime, event.price)
        self._last_tick_processed_at = now_monotonic

        # 5. Check if evaluation interval has elapsed
        if now_monotonic - self._last_eval_at < self._eval_interval_seconds:
            return

        # 6. Build snapshot
        elapsed = self._timeline_manager.get_elapsed_minutes(active_position.entry_time, now_datetime)
        summary = self._timeline_manager.get_market_action_summary()

        snapshot = PositionSnapshot(
            position_id=active_position.position_id,
            symbol=active_position.symbol,
            entry_price=active_position.entry_price,
            current_price=active_position.current_price,
            pnl=active_position.pnl,
            pnl_percent=active_position.pnl_percent,
            elapsed_minutes=elapsed,
            highest_price_since_entry=active_position.highest_price_since_entry,
            lowest_price_since_entry=active_position.lowest_price_since_entry,
            current_stop_loss=active_position.current_stop_loss,
            target_1=active_position.target_1,
            market_action_summary=summary,
        )

        logger.info(
            "ai_position_evaluating",
            position_id=str(snapshot.position_id),
            pnl=snapshot.pnl,
            elapsed=snapshot.elapsed_minutes,
        )

        # 7. Evaluate exit condition via ExitEngine (LLM call)
        eval_res = await self._exit_engine.evaluate(snapshot)
        self._last_eval_at = now_monotonic

        # 8. Save evaluation recommendation
        try:
            await self._exit_rec_repository.save(snapshot, eval_res)
        except Exception as exc:
            logger.error("ai_position_save_recommendation_failed", error=str(exc))

        # 9. Publish recommendation event if it is NOT HOLD
        if eval_res.action != ExitAction.HOLD:
            logger.warn(
                "ai_position_exit_recommended",
                position_id=str(snapshot.position_id),
                action=eval_res.action.value,
                reasoning=eval_res.reasoning,
            )

            rec_event = ExitRecommended(
                correlation_id=active_position.correlation_id,
                position_id=active_position.position_id,
                action=eval_res.action.value,
                reasoning=eval_res.reasoning,
                confidence=eval_res.confidence,
                pnl_at_evaluation=snapshot.pnl,
                elapsed_minutes=snapshot.elapsed_minutes,
            )
            await self._event_publisher.publish(rec_event)

    @handle(PositionClosed)
    async def on_position_closed(self, event: PositionClosed) -> None:
        """Clear timeline data when a position is closed."""
        logger.info("ai_position_received_closed", position_id=str(event.position_id))
        self._timeline_manager.clear()
        self._last_eval_at = 0.0
        self._last_tick_processed_at = 0.0
