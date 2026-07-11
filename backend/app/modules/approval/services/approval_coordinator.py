"""Approval Coordinator — event subscriber that handles inbound events and drives the engine workflow."""

from __future__ import annotations

from typing import Any
from uuid import UUID

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.modules.approval.services.approval_session_manager import ApprovalSessionManager
from backend.app.modules.decision.repositories.recommendation_repository import (
    RecommendationRepository,
)
from backend.app.modules.research.repositories.research_repository import ResearchRepository
from backend.app.modules.debate_engine.repositories.debate_repository import DebateRepository
from backend.app.modules.market_regime.repositories.regime_repository import RegimeRepository
from backend.app.shared.events.risk import RiskApproved, RiskRejected
from backend.app.shared.events.position import PositionClosed
from backend.app.shared.events.market import MarketClosed

logger = structlog.get_logger(__name__)


class ApprovalCoordinator(EventSubscriber):
    """Subscribes to workflow and market events to drive approval session creation and cleanups."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        session_manager: ApprovalSessionManager,
        recommendation_repository: RecommendationRepository,
        research_repository: ResearchRepository,
        debate_repository: DebateRepository,
        regime_repository: RegimeRepository,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="approval",
        )
        self._session_manager = session_manager
        self._recommendation_repo = recommendation_repository
        self._research_repo = research_repository
        self._debate_repo = debate_repository
        self._regime_repo = regime_repository

    @handle(RiskApproved)
    async def on_risk_approved(self, event: RiskApproved) -> None:
        """Triggered when risk assessment is successful. Creates the approval session."""
        correlation_id = event.correlation_id
        logger.info(
            "risk_approved_received_by_approval",
            correlation_id=str(correlation_id),
            symbol=event.symbol,
        )

        try:
            # 1. Fetch Decision Recommendation
            rec = await self._recommendation_repo.get(correlation_id)
            rec_dict = rec.model_dump() if rec else {"symbol": event.symbol, "direction": event.direction}

            # 2. Fetch Research Report
            research_data = None
            try:
                res = await self._research_repo.get(correlation_id)
                if res:
                    research_data = res.model_dump() if hasattr(res, "model_dump") else dict(res)
            except Exception as e:
                logger.debug("failed_to_fetch_research_report", error=str(e))

            # 3. Fetch Debate Report
            debate_data = None
            try:
                deb = await self._debate_repo.get_by_correlation_id(correlation_id)
                if deb:
                    debate_data = deb.model_dump() if hasattr(deb, "model_dump") else dict(deb)
            except Exception as e:
                logger.debug("failed_to_fetch_debate_report", error=str(e))

            # 4. Fetch Regime / Market Snapshot
            market_data = None
            try:
                reg = await self._regime_repo.get_latest()
                if reg:
                    market_data = reg.model_dump() if hasattr(reg, "model_dump") else dict(reg)
            except Exception as e:
                logger.debug("failed_to_fetch_regime_report", error=str(e))

            # 5. Risk assessment mapping
            risk_assessment = {
                "risk_score": event.risk_score,
                "max_loss_amount": event.max_loss,
                "position_value": event.risk_amount,
                "calculated_quantity": int(event.risk_amount / event.max_loss) if event.max_loss > 0 else 50,
                "checks": ["position_sizing", "daily_loss_limit"],
            }

            # Create approval session
            await self._session_manager.create_session(
                correlation_id=correlation_id,
                symbol=event.symbol,
                direction=event.direction,
                risk_assessment=risk_assessment,
                recommendation=rec_dict,
                research_report=research_data,
                debate_report=debate_data,
                market_snapshot=market_data,
            )

        except Exception as exc:
            logger.error(
                "approval_session_creation_failed",
                correlation_id=str(correlation_id),
                error=str(exc),
            )
            raise

    @handle(RiskRejected)
    async def on_risk_rejected(self, event: RiskRejected) -> None:
        """Log and track risk rejections."""
        logger.info(
            "risk_rejected_received_by_approval",
            correlation_id=str(event.correlation_id),
            reason=event.rejection_reason,
        )

    @handle(PositionClosed)
    async def on_position_closed(self, event: PositionClosed) -> None:
        """Triggered when active trade exits. Logs completion."""
        logger.info(
            "position_closed_received_by_approval",
            correlation_id=str(event.correlation_id),
            pnl=event.pnl,
        )

    @handle(MarketClosed)
    async def on_market_closed(self, event: MarketClosed) -> None:
        """Triggered at market close. Automatically rejects any pending approval sessions."""
        logger.info("market_closed_received_by_approval")
        pending = await self._session_manager.get_pending_session()
        if pending:
            logger.info("market_closed_expiring_pending_approval", approval_id=str(pending.approval_id))
            await self._session_manager.reject_session(
                approval_id=pending.approval_id,
                reason="Auto-rejected: Market Closed",
                trader_id=UUID("00000000-0000-0000-0000-000000000000"),
            )
