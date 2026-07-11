"""Publisher for Debate Engine events."""

from uuid import UUID, uuid4
from datetime import datetime, timezone
import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.shared.events.debate import (
    DebateStarted,
    BullCaseCompleted,
    BearCaseCompleted,
    RiskCaseCompleted,
    DebateCompleted,
)

logger = structlog.get_logger(__name__)


class DebatePublisher:
    """Publishes debate lifecycle and agent stance updates to RabbitMQ."""

    def __init__(self, event_publisher: EventPublisher) -> None:
        self._event_publisher = event_publisher

    async def publish_started(self, session_id: UUID, opportunity_id: UUID) -> None:
        """Publish DebateStarted event."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            DebateStarted(
                correlation_id=correlation_id,
                session_id=str(session_id),
                opportunity_id=str(opportunity_id),
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_bull_case_completed(self, session_id: UUID, confidence: float) -> None:
        """Publish BullCaseCompleted event."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            BullCaseCompleted(
                correlation_id=correlation_id,
                session_id=str(session_id),
                stance="BULL",
                confidence=confidence,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_bear_case_completed(self, session_id: UUID, confidence: float) -> None:
        """Publish BearCaseCompleted event."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            BearCaseCompleted(
                correlation_id=correlation_id,
                session_id=str(session_id),
                stance="BEAR",
                confidence=confidence,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_risk_case_completed(self, session_id: UUID, confidence: float) -> None:
        """Publish RiskCaseCompleted event."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            RiskCaseCompleted(
                correlation_id=correlation_id,
                session_id=str(session_id),
                stance="RISK",
                confidence=confidence,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_debate_completed(
        self,
        session_id: UUID,
        opportunity_id: UUID,
        outcome: str,
        strength: float,
    ) -> None:
        """Publish final DebateCompleted event for downstream modules."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            DebateCompleted(
                correlation_id=correlation_id,
                session_id=str(session_id),
                opportunity_id=str(opportunity_id),
                outcome=outcome,
                strength=strength,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )
        logger.info("debate_completed_event_published", opportunity_id=opportunity_id, outcome=outcome)
