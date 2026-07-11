"""Workspace publisher serializing and emitting workflow events to event bus."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.shared.events.approval import TradeApproved, TradeRejected
from backend.app.shared.events.trade_review import (
    PaperTradeSelected,
    ReviewCreated,
    ReviewExpired,
    ReviewUpdated,
    WatchSelected,
)

logger = structlog.get_logger(__name__)


class WorkspacePublisher:
    """Emits review session state transitions onto RabbitMQ exchange topic."""

    def __init__(self, publisher: EventPublisher) -> None:
        self._publisher = publisher

    async def publish_created(self, *, review_id: UUID, correlation_id: UUID, symbol: str) -> None:
        event = ReviewCreated(
            correlation_id=correlation_id,
            review_id=review_id,
            symbol=symbol,
            created_at=datetime.now(UTC),
        )
        await self._publisher.publish(event)
        logger.info("event_published_review_created", review_id=str(review_id))

    async def publish_updated(self, *, review_id: UUID, correlation_id: UUID, status: str) -> None:
        event = ReviewUpdated(
            correlation_id=correlation_id,
            review_id=review_id,
            status=status,
            updated_at=datetime.now(UTC),
        )
        await self._publisher.publish(event)
        logger.info("event_published_review_updated", review_id=str(review_id), status=status)

    async def publish_approved(self, *, review_id: UUID, correlation_id: UUID, symbol: str, approved_by: UUID) -> None:
        # Standard TradeApproved event matching approval spec
        event = TradeApproved(
            correlation_id=correlation_id,
            approval_id=review_id,
            symbol=symbol,
            approved_by=approved_by,
            approved_at=datetime.now(UTC),
        )
        await self._publisher.publish(event)
        logger.info("event_published_trade_approved", review_id=str(review_id))

    async def publish_rejected(self, *, review_id: UUID, correlation_id: UUID, symbol: str, rejected_by: UUID, reason: str) -> None:
        # Standard TradeRejected event matching approval spec
        event = TradeRejected(
            correlation_id=correlation_id,
            approval_id=review_id,
            symbol=symbol,
            rejected_by=rejected_by,
            rejection_reason=reason,
            rejected_at=datetime.now(UTC),
        )
        await self._publisher.publish(event)
        logger.info("event_published_trade_rejected", review_id=str(review_id))

    async def publish_watch_selected(self, *, review_id: UUID, correlation_id: UUID, symbol: str) -> None:
        event = WatchSelected(
            correlation_id=correlation_id,
            review_id=review_id,
            symbol=symbol,
            selected_at=datetime.now(UTC),
        )
        await self._publisher.publish(event)
        logger.info("event_published_watch_selected", review_id=str(review_id))

    async def publish_paper_trade_selected(self, *, review_id: UUID, correlation_id: UUID, symbol: str) -> None:
        event = PaperTradeSelected(
            correlation_id=correlation_id,
            review_id=review_id,
            symbol=symbol,
            selected_at=datetime.now(UTC),
        )
        await self._publisher.publish(event)
        logger.info("event_published_paper_selected", review_id=str(review_id))

    async def publish_expired(self, *, review_id: UUID, correlation_id: UUID, symbol: str) -> None:
        event = ReviewExpired(
            correlation_id=correlation_id,
            review_id=review_id,
            symbol=symbol,
            expired_at=datetime.now(UTC),
        )
        await self._publisher.publish(event)
        logger.info("event_published_review_expired", review_id=str(review_id))
