"""Event subscriber coordinating the trade review workspace lifecycle based on system-wide messages."""

from __future__ import annotations

from uuid import UUID

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.modules.trade_review.services.review_session_manager import ReviewSessionManager
from backend.app.modules.decision.repositories.recommendation_repository import RecommendationRepository
from backend.app.modules.research.repositories.research_repository import ResearchRepository
from backend.app.modules.debate_engine.repositories.debate_repository import DebateRepository
from backend.app.modules.mentor_ai.services.mentor_service import MentorService
from backend.app.shared.events.risk import RiskApproved
from backend.app.shared.events.position import PositionClosed

logger = structlog.get_logger(__name__)


class TradeReviewCoordinator(EventSubscriber):
    """Listens to risk assessment approvals, initializing the manual review workspace flow."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        session_manager: ReviewSessionManager,
        recommendation_repo: RecommendationRepository,
        research_repo: ResearchRepository,
        debate_repo: DebateRepository,
        mentor_service: MentorService,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="trade_review",
        )
        self._session_manager = session_manager
        self._rec_repo = recommendation_repo
        self._research_repo = research_repo
        self._debate_repo = debate_repo
        self._mentor_service = mentor_service

    @handle(RiskApproved)
    async def on_risk_approved(self, event: RiskApproved) -> None:
        """Triggered when Risk Department approves recommendation. Creates interactive workspace."""
        correlation_id = event.correlation_id
        symbol = event.symbol
        direction = event.direction

        logger.info(
            "on_risk_approved_triggering_review_session",
            correlation_id=str(correlation_id),
            symbol=symbol,
        )

        # 1. Gather all required report inputs
        # Recommendation
        rec = None
        try:
            rec_entity = await self._rec_repo.get(correlation_id)
            if rec_entity:
                rec = rec_entity.model_dump()
        except Exception as exc:
            logger.debug("recommendation_fetch_failed", error=str(exc))

        # A missing recommendation after RiskApproved is a data-consistency
        # failure. NEVER fabricate trade parameters for a human approver —
        # fail closed so no invented numbers can ever be reviewed or executed.
        if not rec:
            logger.error(
                "trade_review_aborted_missing_recommendation",
                correlation_id=str(correlation_id),
                symbol=symbol,
            )
            return

        # Research report
        res_report = None
        try:
            res_entity = await self._research_repo.get(correlation_id)
            if res_entity:
                res_report = res_entity.model_dump()
        except Exception as exc:
            logger.debug("research_report_fetch_failed", error=str(exc))

        # Debate report
        deb_report = None
        try:
            deb_entity = await self._debate_repo.get_debate_report(correlation_id)
            if deb_entity:
                # Format to dictionary
                deb_report = {
                    "bull_arguments": deb_entity.bull_case.arguments if hasattr(deb_entity.bull_case, "arguments") else [],
                    "bear_arguments": deb_entity.bear_case.arguments if hasattr(deb_entity.bear_case, "arguments") else [],
                }
        except Exception as exc:
            logger.debug("debate_report_fetch_failed", error=str(exc))

        # Mentor context — only what the mentor actually produced
        mentor_ctx = None
        try:
            m_ctx = await self._mentor_service.get_cached_context()
            if m_ctx:
                mentor_ctx = {
                    "bias": m_ctx.bias,
                    "important_level": float(m_ctx.watch_levels[0]) if m_ctx.watch_levels else 0.0,
                    "avoid": m_ctx.avoid,
                    "special_notes": m_ctx.raw_notes[:100] if m_ctx.raw_notes else "",
                }
        except Exception as exc:
            logger.debug("mentor_context_fetch_failed", error=str(exc))

        # Risk report mapping — quantity comes from Risk's sized metadata;
        # 0 means "sizing unknown" and fails closed downstream.
        metadata = getattr(event, "metadata", None) or {}
        calculated_quantity = int(metadata.get("calculated_quantity") or 0)
        if calculated_quantity <= 0:
            logger.warning(
                "trade_review_missing_sized_quantity",
                correlation_id=str(correlation_id),
                symbol=symbol,
            )
        risk_assessment = {
            "risk_score": event.risk_score,
            "max_loss_amount": event.max_loss,
            "position_value": event.risk_amount,
            "calculated_quantity": calculated_quantity,
        }

        # 2. Initialize the manual workspace review session
        await self._session_manager.create_session(
            correlation_id=correlation_id,
            symbol=symbol,
            direction=direction,
            risk_assessment=risk_assessment,
            recommendation=rec,
            research_report=res_report,
            debate_report=deb_report,
            mentor_context=mentor_ctx,
        )

    @handle(PositionClosed)
    async def on_position_closed(self, event: PositionClosed) -> None:
        """Triggered when a trade position is closed. Logs learnings and virtual watch outcomes."""
        logger.info(
            "on_position_closed_updating_workspace_stats",
            position_id=str(event.position_id),
            correlation_id=str(event.correlation_id),
        )
        # Release state constraints if needed
