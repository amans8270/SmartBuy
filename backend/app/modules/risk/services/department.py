"""Risk Department service."""

from datetime import UTC, date, datetime
from uuid import UUID

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.modules.decision.repositories.recommendation_repository import (
    RecommendationRepository,
)
from backend.app.modules.risk.domain.entities import RiskAssessment, RiskCheck
from backend.app.modules.risk.repositories.risk_repository import RiskRepository
from backend.app.modules.risk.services.daily_loss_tracker import DailyLossTracker
from backend.app.modules.risk.services.position_sizer import PositionSizer
from backend.app.shared.events.decision import DecisionCompleted
from backend.app.shared.events.risk import RiskValidationCompleted

logger = structlog.get_logger(__name__)


class RiskDepartment(EventSubscriber):
    """Validates trade proposals against position sizing and daily loss limits."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        redis_manager: RedisManager,
        recommendation_repository: RecommendationRepository,
        risk_repository: RiskRepository,
        event_publisher: EventPublisher,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="risk",
        )
        self._redis_manager = redis_manager
        self._recommendation_repository = recommendation_repository
        self._risk_repository = risk_repository
        self._event_publisher = event_publisher
        self._position_sizer = PositionSizer()
        self._daily_loss_tracker = DailyLossTracker()

    @handle(DecisionCompleted)
    async def on_decision_completed(self, event: DecisionCompleted) -> None:
        """Handle decision completion and perform risk validation."""
        correlation_id = event.correlation_id

        logger.info(
            "decision_completed_received_by_risk",
            correlation_id=str(correlation_id),
        )

        try:
            # 1. Fetch recommendation
            rec = await self._recommendation_repository.get(correlation_id)
            if not rec or rec.action == "WAIT":
                logger.info(
                    "risk_skipped",
                    correlation_id=str(correlation_id),
                    reason="no recommendation or WAIT action",
                )
                return

            # 2. Read realized P&L from Redis
            redis_client = self._redis_manager.client
            today_str = date.today().isoformat()
            daily_pnl_raw = await redis_client.get(f"risk:daily_pnl:{today_str}")
            realized_pnl = float(daily_pnl_raw) if daily_pnl_raw else 0.0

            # 3. Position sizing
            entry_price = rec.entry_price or 0.0
            quantity, lot_size, sizing_rejected, sizing_msg = self._position_sizer.calculate(
                balance=self._settings.account_balance,
                risk_pct=self._settings.risk_per_trade_pct,
                entry_price=entry_price,
                stop_loss=rec.stop_loss,
                symbol=rec.symbol,
            )

            checks: list[RiskCheck] = []

            checks.append(RiskCheck(
                name="position_sizing",
                passed=not sizing_rejected,
                calculated_value=float(quantity),
                threshold=float(lot_size),
                message=sizing_msg,
            ))

            if sizing_rejected:
                assessment = RiskAssessment(
                    correlation_id=correlation_id,
                    decision="REJECTED",
                    calculated_quantity=0,
                    position_value=0.0,
                    max_loss_amount=0.0,
                    daily_loss_used_today=abs(realized_pnl),
                    daily_loss_remaining=self._settings.max_daily_loss - abs(realized_pnl),
                    checks=checks,
                )
                await self._risk_repository.save(assessment)
                await self._publish_result(correlation_id, rec.symbol, assessment)
                return

            # 4. Daily loss check
            sl_distance = abs(entry_price - rec.stop_loss)
            potential_max_loss = sl_distance * quantity
            position_value = entry_price * quantity

            daily_passed, daily_used, daily_remaining, daily_msg = (
                self._daily_loss_tracker.check(
                    realized_pnl_today=realized_pnl,
                    potential_max_loss=potential_max_loss,
                    max_daily_loss=self._settings.max_daily_loss,
                )
            )

            checks.append(RiskCheck(
                name="daily_loss_limit",
                passed=daily_passed,
                calculated_value=daily_used + potential_max_loss,
                threshold=self._settings.max_daily_loss,
                message=daily_msg,
            ))

            decision = "APPROVED" if daily_passed else "REJECTED"

            assessment = RiskAssessment(
                correlation_id=correlation_id,
                decision=decision,
                calculated_quantity=quantity,
                position_value=position_value,
                max_loss_amount=potential_max_loss,
                daily_loss_used_today=daily_used,
                daily_loss_remaining=daily_remaining,
                checks=checks,
            )

            await self._risk_repository.save(assessment)
            await self._publish_result(correlation_id, rec.symbol, assessment)

        except Exception as exc:
            logger.error(
                "risk_processing_failed",
                correlation_id=str(correlation_id),
                error=str(exc),
            )
            raise

    async def _publish_result(
        self, correlation_id: UUID, symbol: str, assessment: RiskAssessment
    ) -> None:
        """Publish a RiskValidationCompleted event."""
        event = RiskValidationCompleted(
            correlation_id=correlation_id,
            symbol=symbol,
            passed=assessment.decision == "APPROVED",
            risk_score=0.0,
            checks=[c.name for c in assessment.checks],
        )
        await self._event_publisher.publish(event)
        logger.info(
            "risk_validation_published",
            correlation_id=str(correlation_id),
            decision=assessment.decision,
        )
