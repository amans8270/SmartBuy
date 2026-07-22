"""Approval Session Manager — handles creation, approval, and rejection lifecycles of approval sessions."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import structlog

from backend.app.core.config.settings import Settings
from backend.app.modules.approval.cache.approval_cache import ApprovalCache
from backend.app.modules.approval.domain.entities import ApprovalSession, ApprovalStatus
from backend.app.modules.approval.domain.exceptions import (
    ApprovalException,
    ApprovalSessionNotFoundException,
    DuplicateApprovalException,
    ExpiredApprovalException,
    InvalidApprovalException,
)
from backend.app.modules.approval.repositories.approval_repository import ApprovalRepository
from backend.app.modules.approval.services.approval_audit_service import ApprovalAuditService
from backend.app.modules.approval.services.approval_publisher import ApprovalPublisher
from backend.app.modules.approval.services.workflow_lock_manager import WorkflowLockManager
from backend.app.modules.approval.services.ws_broadcaster import approval_ws_manager
from backend.app.modules.approval.validators.approval_validator import ApprovalValidator
from backend.app.modules.approval.workflow.trade_card_builder import TradeCardBuilder
from backend.app.modules.approval.schemas.schemas import ApprovalEventDTO, TradeCardDTO
from backend.app.modules.position.services.position_manager import PositionManager
from backend.app.modules.broker.connections.base import BrokerConnection

logger = structlog.get_logger(__name__)


class ApprovalSessionManager:
    """Orchestrates approval session state transitions, rules validation, and persistence.

    Enforces the Single Trade Rule and coordinates cache/repository syncs.
    """

    def __init__(
        self,
        settings: Settings,
        repository: ApprovalRepository,
        cache: ApprovalCache,
        publisher: ApprovalPublisher,
        audit_service: ApprovalAuditService,
        lock_manager: WorkflowLockManager,
        validator: ApprovalValidator,
        card_builder: TradeCardBuilder,
        position_manager: PositionManager,
        broker_connection: BrokerConnection,
    ) -> None:
        self._settings = settings
        self._repo = repository
        self._cache = cache
        self._publisher = publisher
        self._audit = audit_service
        self._lock_manager = lock_manager
        self._validator = validator
        self._card_builder = card_builder
        self._position_manager = position_manager
        self._broker_connection = broker_connection
        # Core EventPublisher is attached to ApprovalPublisher as _publisher
        self._core_event_publisher = getattr(publisher, "_publisher", None)

    async def create_session(
        self,
        *,
        correlation_id: UUID,
        symbol: str,
        direction: str,
        risk_assessment: dict[str, Any],
        recommendation: dict[str, Any],
        research_report: dict[str, Any] | None = None,
        debate_report: dict[str, Any] | None = None,
        market_snapshot: dict[str, Any] | None = None,
    ) -> ApprovalSession:
        """Create and initialize a new approval session.

        Enforces the Single Trade Rule: auto-rejects if a position is active.
        """
        logger.info("creating_approval_session", correlation_id=str(correlation_id), symbol=symbol)

        timeout = int(self._settings.state_user_approval_timeout_seconds)
        created_at = datetime.now(UTC)
        expires_at = created_at + timedelta(seconds=timeout)

        # Build trade card
        trade_card = self._card_builder.build(
            recommendation=recommendation,
            risk_assessment=risk_assessment,
            research_report=research_report,
            debate_report=debate_report,
            market_snapshot=market_snapshot,
            timeout_seconds=timeout,
        )

        risk_summary = self._card_builder.build_risk_summary(risk_assessment)
        evidence_summary = self._card_builder.build_evidence_summary(
            research_report, debate_report
        )

        # Base session
        session = ApprovalSession(
            correlation_id=correlation_id,
            status=ApprovalStatus.CREATED,
            expires_in=timeout,
            created_at=created_at,
            expires_at=expires_at,
            trade_card=trade_card,
            risk_summary=risk_summary,
            evidence_summary=evidence_summary,
            decision_id=recommendation.get("recommendation_id") or recommendation.get("decision_id"),
            risk_id=risk_assessment.get("assessment_id") or risk_assessment.get("risk_id"),
        )

        # Check Single Trade Rule
        has_active = self._position_manager.get_active_position() is not None
        if has_active:
            # Auto-reject the workflow session
            session = session.transition_to(ApprovalStatus.REJECTED)
            session = session.model_copy(
                update={
                    "rejection_reason": "Auto-rejected: Single Trade Rule (position active)",
                    "rejected_at": datetime.now(UTC),
                }
            )
            await self._repo.save_session(session)

            await self._audit.record_action(
                approval_id=session.approval_id,
                correlation_id=correlation_id,
                action=ApprovalStatus.REJECTED,
                reason=session.rejection_reason,
                decision_id=session.decision_id,
                risk_id=session.risk_id,
            )

            await self._publisher.publish_rejected(
                approval_id=session.approval_id,
                correlation_id=correlation_id,
                symbol=symbol,
                rejected_by=UUID("00000000-0000-0000-0000-000000000000"),
                reason=session.rejection_reason,
            )

            # Transition directly to archive
            archived = session.transition_to(ApprovalStatus.ARCHIVED)
            await self._repo.save_session(archived)
            await self._publisher.publish_archived(
                approval_id=session.approval_id,
                correlation_id=correlation_id,
            )
            return archived

        # Happy path: transition to PENDING
        session = session.transition_to(ApprovalStatus.PENDING)
        await self._repo.save_session(session)

        # Cache session in Redis
        await self._cache.cache_session(session)
        await self._cache.set_pending(session.approval_id, timeout)
        await self._cache.set_countdown(session.approval_id, expires_at.timestamp())

        # Audit CREATED and PENDING
        await self._audit.record_action(
            approval_id=session.approval_id,
            correlation_id=correlation_id,
            action=ApprovalStatus.CREATED,
            reason="Risk validation passed, approval workflow created",
            decision_id=session.decision_id,
            risk_id=session.risk_id,
        )
        await self._audit.record_action(
            approval_id=session.approval_id,
            correlation_id=correlation_id,
            action=ApprovalStatus.PENDING,
            reason="Awaiting trader manual approval action",
            decision_id=session.decision_id,
            risk_id=session.risk_id,
        )

        # Publish events
        await self._publisher.publish_created(
            approval_id=session.approval_id,
            correlation_id=correlation_id,
            symbol=symbol,
        )
        await self._publisher.publish_pending(
            approval_id=session.approval_id,
            correlation_id=correlation_id,
            symbol=symbol,
            expires_at=expires_at,
        )

        # Broadcast WebSocket event
        # Build TradeCardDTO
        card_dto = TradeCardDTO(**trade_card.model_dump())
        await approval_ws_manager.broadcast_event(
            ApprovalEventDTO(
                approval_id=session.approval_id,
                correlation_id=correlation_id,
                status=ApprovalStatus.PENDING,
                event="new_approval",
                trade_card=card_dto,
                message="New approval session pending",
            )
        )

        return session

    async def approve_session(
        self,
        approval_id: UUID,
        trader_id: UUID,
        trader_ip: str | None = None,
    ) -> ApprovalSession:
        """Approve the pending trade recommendation."""
        session = await self._repo.get_session(approval_id)
        if not session:
            raise ApprovalSessionNotFoundException(approval_id)

        # Check concurrency and lock
        is_locked = await self._lock_manager.is_locked(session.correlation_id)

        # Enforce pre-approval rules
        has_active = self._position_manager.get_active_position() is not None
        self._validator.validate_approve(
            session_status=session.status,
            seconds_remaining=session.seconds_remaining,
            has_active_position=has_active,
            is_locked=is_locked,
        )

        # Acquire lock to prevent double approval
        await self._lock_manager.acquire_lock(session.correlation_id)

        try:
            logger.info("approving_session", approval_id=str(approval_id))

            # Transition PENDING -> APPROVED
            approved_session = session.transition_to(ApprovalStatus.APPROVED)
            approved_session = approved_session.model_copy(
                update={
                    "approved_by": trader_id,
                    "trader_ip": trader_ip,
                }
            )
            await self._repo.save_session(approved_session)

            # Record audit
            await self._audit.record_action(
                approval_id=approval_id,
                correlation_id=session.correlation_id,
                action=ApprovalStatus.APPROVED,
                actor_id=trader_id,
                trader_ip=trader_ip,
                reason="Trader manual approval confirmed",
                decision_id=session.decision_id,
                risk_id=session.risk_id,
            )

            # Publish TradeApproved
            symbol = session.trade_card.instrument if session.trade_card else "UNKNOWN"
            await self._publisher.publish_approved(
                approval_id=approval_id,
                correlation_id=session.correlation_id,
                symbol=symbol,
                approved_by=trader_id,
            )

            # Forward to Execution department (critical pipeline link)
            try:
                from backend.app.shared.events.execution import ExecutionRequested

                card = session.trade_card
                qty = 0
                entry = 0.0
                stop = 0.0
                direction = "BUY"
                if card is not None:
                    qty = int(getattr(card, "quantity", 0) or getattr(card, "position_size", 0) or 0)
                    entry = float(getattr(card, "entry_price", 0.0) or 0.0)
                    stop = float(getattr(card, "stop_loss", 0.0) or 0.0)
                    direction = str(getattr(card, "direction", None) or getattr(card, "side", None) or "BUY")
                if session.risk_summary:
                    qty = qty or int(getattr(session.risk_summary, "calculated_quantity", 0) or 0)
                    if hasattr(session.risk_summary, "model_dump"):
                        rs = session.risk_summary.model_dump()
                        qty = qty or int(rs.get("calculated_quantity") or rs.get("quantity") or 0)
                if qty <= 0:
                    raise ApprovalException(
                        "Cannot approve: quantity missing from trade card / risk summary"
                    )
                if not symbol or str(symbol).upper() == "UNKNOWN":
                    raise ApprovalException("Cannot approve: symbol missing from trade card")
                if self._core_event_publisher is not None:
                    await self._core_event_publisher.publish(
                        ExecutionRequested(
                            correlation_id=session.correlation_id,
                            symbol=symbol,
                            direction=direction,
                            quantity=qty,
                            entry_price=entry,
                            stop_loss=stop,
                        )
                    )
                else:
                    logger.error("approval_missing_core_event_publisher", approval_id=str(approval_id))
                    raise ApprovalException("Cannot approve: execution publisher unavailable")
            except Exception as exc:
                logger.error(
                    "approval_execution_request_failed",
                    approval_id=str(approval_id),
                    error=str(exc),
                )

            # Broadcast WebSocket
            await approval_ws_manager.broadcast_event(
                ApprovalEventDTO(
                    approval_id=approval_id,
                    correlation_id=session.correlation_id,
                    status=ApprovalStatus.APPROVED,
                    event="approved",
                    message="Trade approved by trader",
                )
            )

            # Archive the session: APPROVED -> ARCHIVED
            archived_session = approved_session.transition_to(ApprovalStatus.ARCHIVED)
            await self._repo.save_session(archived_session)

            await self._audit.record_action(
                approval_id=approval_id,
                correlation_id=session.correlation_id,
                action=ApprovalStatus.ARCHIVED,
                reason="Archive session after successful approval",
                decision_id=session.decision_id,
                risk_id=session.risk_id,
            )

            # Invalidate Redis cache
            await self._cache.invalidate_session(approval_id)
            await self._cache.clear_pending()
            await self._cache.clear_countdown(approval_id)

            await self._publisher.publish_archived(
                approval_id=approval_id,
                correlation_id=session.correlation_id,
            )

            return archived_session

        finally:
            # Release lock
            await self._lock_manager.release_lock(session.correlation_id)

    async def reject_session(
        self,
        approval_id: UUID,
        reason: str,
        trader_id: UUID,
        trader_ip: str | None = None,
    ) -> ApprovalSession:
        """Reject the pending trade recommendation."""
        session = await self._repo.get_session(approval_id)
        if not session:
            raise ApprovalSessionNotFoundException(approval_id)

        # Enforce reject rules
        self._validator.validate_reject(
            session_status=session.status,
            reason=reason,
        )

        logger.info("rejecting_session", approval_id=str(approval_id), reason=reason)

        # Transition PENDING -> REJECTED
        rejected_session = session.transition_to(ApprovalStatus.REJECTED)
        rejected_session = rejected_session.model_copy(
            update={
                "rejected_by": trader_id,
                "rejection_reason": reason,
                "trader_ip": trader_ip,
            }
        )
        await self._repo.save_session(rejected_session)

        # Record audit
        await self._audit.record_action(
            approval_id=approval_id,
            correlation_id=session.correlation_id,
            action=ApprovalStatus.REJECTED,
            actor_id=trader_id,
            trader_ip=trader_ip,
            reason=reason,
            decision_id=session.decision_id,
            risk_id=session.risk_id,
        )

        # Publish TradeRejected
        symbol = session.trade_card.instrument if session.trade_card else "UNKNOWN"
        await self._publisher.publish_rejected(
            approval_id=approval_id,
            correlation_id=session.correlation_id,
            symbol=symbol,
            rejected_by=trader_id,
            reason=reason,
        )

        # Broadcast WebSocket
        await approval_ws_manager.broadcast_event(
            ApprovalEventDTO(
                approval_id=approval_id,
                correlation_id=session.correlation_id,
                status=ApprovalStatus.REJECTED,
                event="rejected",
                message=f"Trade rejected: {reason}",
            )
        )

        # Archive session: REJECTED -> ARCHIVED
        archived_session = rejected_session.transition_to(ApprovalStatus.ARCHIVED)
        await self._repo.save_session(archived_session)

        await self._audit.record_action(
            approval_id=approval_id,
            correlation_id=session.correlation_id,
            action=ApprovalStatus.ARCHIVED,
            reason="Archive session after rejection",
            decision_id=session.decision_id,
            risk_id=session.risk_id,
        )

        # Invalidate Redis cache
        await self._cache.invalidate_session(approval_id)
        await self._cache.clear_pending()
        await self._cache.clear_countdown(approval_id)

        await self._publisher.publish_archived(
            approval_id=approval_id,
            correlation_id=session.correlation_id,
        )

        return archived_session
