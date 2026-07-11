"""Approval Event Publisher — publishes approval events to the event bus."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.shared.events.approval import (
    ApprovalArchived,
    ApprovalCreated,
    ApprovalPending,
    TradeApproved,
    TradeExpired,
    TradeRejected,
)

logger = structlog.get_logger(__name__)


class ApprovalPublisher:
    """Publishes approval lifecycle events to the shared event bus."""

    def __init__(self, publisher: EventPublisher) -> None:
        self._publisher = publisher

    async def publish_created(
        self,
        *,
        approval_id: UUID,
        correlation_id: UUID,
        symbol: str,
    ) -> None:
        """Publish ApprovalCreated."""
        event = ApprovalCreated(
            correlation_id=correlation_id,
            approval_id=approval_id,
            symbol=symbol,
            created_at=datetime.now(UTC),
        )
        await self._publisher.publish(event)
        logger.info("event_published_approval_created", approval_id=str(approval_id))

    async def publish_pending(
        self,
        *,
        approval_id: UUID,
        correlation_id: UUID,
        symbol: str,
        expires_at: datetime,
    ) -> None:
        """Publish ApprovalPending."""
        event = ApprovalPending(
            correlation_id=correlation_id,
            approval_id=approval_id,
            symbol=symbol,
            expires_at=expires_at,
        )
        await self._publisher.publish(event)
        logger.info("event_published_approval_pending", approval_id=str(approval_id))

    async def publish_approved(
        self,
        *,
        approval_id: UUID,
        correlation_id: UUID,
        symbol: str,
        approved_by: UUID,
    ) -> None:
        """Publish TradeApproved."""
        event = TradeApproved(
            correlation_id=correlation_id,
            approval_id=approval_id,
            symbol=symbol,
            approved_by=approved_by,
            approved_at=datetime.now(UTC),
        )
        await self._publisher.publish(event)
        logger.info("event_published_trade_approved", approval_id=str(approval_id))

    async def publish_rejected(
        self,
        *,
        approval_id: UUID,
        correlation_id: UUID,
        symbol: str,
        rejected_by: UUID,
        reason: str,
    ) -> None:
        """Publish TradeRejected."""
        event = TradeRejected(
            correlation_id=correlation_id,
            approval_id=approval_id,
            symbol=symbol,
            rejected_by=rejected_by,
            rejection_reason=reason,
            rejected_at=datetime.now(UTC),
        )
        await self._publisher.publish(event)
        logger.info("event_published_trade_rejected", approval_id=str(approval_id))

    async def publish_expired(
        self,
        *,
        approval_id: UUID,
        correlation_id: UUID,
        symbol: str,
    ) -> None:
        """Publish TradeExpired."""
        event = TradeExpired(
            correlation_id=correlation_id,
            approval_id=approval_id,
            symbol=symbol,
            expired_at=datetime.now(UTC),
        )
        await self._publisher.publish(event)
        logger.info("event_published_trade_expired", approval_id=str(approval_id))

    async def publish_archived(
        self,
        *,
        approval_id: UUID,
        correlation_id: UUID,
    ) -> None:
        """Publish ApprovalArchived."""
        event = ApprovalArchived(
            correlation_id=correlation_id,
            approval_id=approval_id,
            archived_at=datetime.now(UTC),
        )
        await self._publisher.publish(event)
        logger.info("event_published_approval_archived", approval_id=str(approval_id))
