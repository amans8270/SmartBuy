"""Publisher for Decision Department events."""

from datetime import datetime, timezone
from uuid import UUID

import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.shared.events.decision import (
    DecisionCompleted,
    DecisionStarted,
    RecommendationCreated,
    RecommendationRejected,
)

logger = structlog.get_logger(__name__)


class DecisionPublisher:
    """Publishes decision workflows and recommendation events to RabbitMQ."""

    def __init__(self, event_publisher: EventPublisher) -> None:
        self._event_publisher = event_publisher

    async def publish_started(
        self,
        session_id: UUID,
        opportunity_id: UUID,
        *,
        correlation_id: UUID | None = None,
    ) -> None:
        """Publish DecisionStarted event."""
        cid = correlation_id or opportunity_id
        await self._event_publisher.publish(
            DecisionStarted(
                correlation_id=cid,
                session_id=str(session_id),
                opportunity_id=str(opportunity_id),
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_recommendation_created(
        self,
        session_id: UUID,
        opportunity_id: UUID,
        recommendation: str,
        confidence: float,
        quality: str,
        *,
        correlation_id: UUID | None = None,
    ) -> None:
        """Publish RecommendationCreated event."""
        cid = correlation_id or opportunity_id
        await self._event_publisher.publish(
            RecommendationCreated(
                correlation_id=cid,
                session_id=str(session_id),
                opportunity_id=str(opportunity_id),
                recommendation=recommendation,
                confidence=confidence,
                quality=quality,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_recommendation_rejected(
        self,
        session_id: UUID,
        opportunity_id: UUID,
        reason: str,
        *,
        correlation_id: UUID | None = None,
    ) -> None:
        """Publish RecommendationRejected event."""
        cid = correlation_id or opportunity_id
        await self._event_publisher.publish(
            RecommendationRejected(
                correlation_id=cid,
                session_id=str(session_id),
                opportunity_id=str(opportunity_id),
                reason=reason,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_decision_completed(
        self,
        session_id: UUID,
        opportunity_id: UUID,
        recommendation: str,
        confidence: float,
        *,
        correlation_id: UUID | None = None,
    ) -> None:
        """Publish final DecisionCompleted event with stable correlation_id."""
        cid = correlation_id or opportunity_id
        await self._event_publisher.publish(
            DecisionCompleted(
                correlation_id=cid,
                session_id=str(session_id),
                opportunity_id=str(opportunity_id),
                recommendation=recommendation,
                confidence=confidence,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )
        logger.info(
            "decision_completed_event_published",
            opportunity_id=str(opportunity_id),
            correlation_id=str(cid),
            recommendation=recommendation,
        )
