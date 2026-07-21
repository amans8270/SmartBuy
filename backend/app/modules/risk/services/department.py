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
from backend.app.shared.events.risk import (
    RiskApproved,
    RiskRejected,
    RiskValidationCompleted,
)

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
        recommendation = getattr(event, "recommendation", None) or getattr(event, "decision", None)

        logger.info(
            "decision_completed_received_by_risk",
            correlation_id=str(correlation_id),
            recommendation=recommendation,
        )

        try:
            # Skip non-actionable decisions early when payload is explicit
            if recommendation and str(recommendation).upper() in {
                "WAIT",
                "REJECT",
                "HOLD",
                "NO_TRADE",
            }:
                logger.info(
                    "risk_skipped",
                    correlation_id=str(correlation_id),
                    reason=f"non-actionable decision: {recommendation}",
                )
                return

            # 1. Fetch recommendation (authoritative entry/SL/qty inputs)
            rec = await self._recommendation_repository.get(correlation_id)
            if not rec or str(rec.action).upper() in {"WAIT", "REJECT", "HOLD"}:
                logger.info(
                    "risk_skipped",
                    correlation_id=str(correlation_id),
                    reason="no recommendation or WAIT/REJECT action",
                )
                return

            # 2. Read realized P&L from Redis (IST trading day key)
            redis_client = self._redis_manager.client
            today_str = date.today().isoformat()
            daily_pnl_raw = await redis_client.get(f"risk:daily_pnl:{today_str}")
            if daily_pnl_raw is None:
                realized_pnl = 0.0
            else:
                realized_pnl = float(
                    daily_pnl_raw.decode() if isinstance(daily_pnl_raw, bytes) else daily_pnl_raw
                )

            direction = "BUY"
            if rec.option_type:
                direction = f"BUY_{rec.option_type}"
            if str(rec.action).upper().startswith("SELL"):
                direction = str(rec.action).upper()

            # 3. Position sizing
            entry_price = float(rec.entry_price or 0.0)
            stop_loss = float(rec.stop_loss or 0.0)
            quantity, lot_size, sizing_rejected, sizing_msg = self._position_sizer.calculate(
                balance=self._settings.account_balance,
                risk_pct=self._settings.risk_per_trade_pct,
                entry_price=entry_price,
                stop_loss=stop_loss,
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
                    daily_loss_used_today=max(0.0, -realized_pnl),
                    daily_loss_remaining=max(
                        0.0, self._settings.max_daily_loss - max(0.0, -realized_pnl)
                    ),
                    checks=checks,
                )
                await self._risk_repository.save(assessment)
                await self._publish_result(
                    correlation_id=correlation_id,
                    symbol=rec.symbol,
                    direction=direction,
                    assessment=assessment,
                    rejection_reason=sizing_msg,
                )
                return

            # 4. Daily loss check (options long: max loss ≈ SL distance * qty)
            sl_distance = abs(entry_price - stop_loss)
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

            # 5. Hard floors for live safety
            min_rr = 1.2
            rr = float(rec.risk_reward_ratio or 0.0)
            rr_ok = rr >= min_rr or (rec.target_1 and entry_price and stop_loss and
                abs(float(rec.target_1) - entry_price) / max(sl_distance, 1e-9) >= min_rr)
            checks.append(RiskCheck(
                name="min_risk_reward",
                passed=bool(rr_ok),
                calculated_value=float(rr),
                threshold=float(min_rr),
                message="R:R ok" if rr_ok else f"R:R {rr:.2f} below {min_rr}",
            ))

            min_confidence = 55.0
            conf = float(rec.confidence_score or 0.0)
            conf_ok = conf >= min_confidence
            checks.append(RiskCheck(
                name="min_confidence",
                passed=conf_ok,
                calculated_value=conf,
                threshold=min_confidence,
                message="confidence ok" if conf_ok else f"confidence {conf:.1f} < {min_confidence}",
            ))

            all_passed = daily_passed and bool(rr_ok) and conf_ok
            decision = "APPROVED" if all_passed else "REJECTED"
            rejection_reason = "; ".join(c.message for c in checks if not c.passed) or None

            # Persist risk-sized quantity back onto recommendation path consumers
            if all_passed and quantity > 0 and rec.quantity != quantity:
                from backend.app.modules.decision.domain.entities import TradeRecommendation

                sized = TradeRecommendation(
                    recommendation_id=rec.recommendation_id,
                    correlation_id=rec.correlation_id,
                    action=rec.action,
                    symbol=rec.symbol,
                    option_type=rec.option_type,
                    strike_price=rec.strike_price,
                    entry_price=rec.entry_price,
                    stop_loss=rec.stop_loss,
                    target_1=rec.target_1,
                    target_2=rec.target_2,
                    quantity=quantity,
                    probability_score=rec.probability_score,
                    confidence_score=rec.confidence_score,
                    risk_reward_ratio=rec.risk_reward_ratio,
                    reasoning=rec.reasoning,
                    key_factors=list(rec.key_factors or []),
                    created_at=rec.created_at,
                )
                await self._recommendation_repository.save(sized)

            assessment = RiskAssessment(
                correlation_id=correlation_id,
                decision=decision,
                calculated_quantity=quantity if all_passed else 0,
                position_value=position_value if all_passed else 0.0,
                max_loss_amount=potential_max_loss if all_passed else 0.0,
                daily_loss_used_today=daily_used,
                daily_loss_remaining=daily_remaining,
                checks=checks,
            )

            await self._risk_repository.save(assessment)
            await self._publish_result(
                correlation_id=correlation_id,
                symbol=rec.symbol,
                direction=direction,
                assessment=assessment,
                rejection_reason=rejection_reason,
            )

        except Exception as exc:
            logger.error(
                "risk_processing_failed",
                correlation_id=str(correlation_id),
                error=str(exc),
            )
            raise

    async def _publish_result(
        self,
        *,
        correlation_id: UUID,
        symbol: str,
        direction: str,
        assessment: RiskAssessment,
        rejection_reason: str | None = None,
    ) -> None:
        """Publish RiskApproved/RiskRejected (pipeline) plus RiskValidationCompleted (audit)."""
        passed = assessment.decision == "APPROVED"
        risk_score = min(
            100.0,
            max(0.0, 100.0 * (assessment.daily_loss_remaining / max(self._settings.max_daily_loss, 1.0))),
        )

        if passed:
            await self._event_publisher.publish(
                RiskApproved(
                    correlation_id=correlation_id,
                    symbol=symbol,
                    direction=direction,
                    risk_score=risk_score,
                    risk_amount=float(assessment.position_value),
                    max_loss=float(assessment.max_loss_amount),
                    metadata={
                        "calculated_quantity": assessment.calculated_quantity,
                        "checks": [c.name for c in assessment.checks],
                    },
                )
            )
        else:
            await self._event_publisher.publish(
                RiskRejected(
                    correlation_id=correlation_id,
                    symbol=symbol,
                    direction=direction,
                    rejection_reason=rejection_reason or "Risk checks failed",
                    risk_score=risk_score,
                )
            )

        await self._event_publisher.publish(
            RiskValidationCompleted(
                correlation_id=correlation_id,
                symbol=symbol,
                passed=passed,
                risk_score=risk_score,
                checks=[c.name for c in assessment.checks],
            )
        )
        logger.info(
            "risk_validation_published",
            correlation_id=str(correlation_id),
            decision=assessment.decision,
            quantity=assessment.calculated_quantity,
        )
