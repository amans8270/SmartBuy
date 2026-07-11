"""Publisher for Trade Opportunity Engine events."""

from uuid import UUID, uuid4
from datetime import datetime, timezone
import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.trade_opportunity.domain.entities import TradeOpportunity
from backend.app.shared.events.opportunity import (
    OpportunityCreated,
    OpportunityRejected,
    OpportunityUpdated,
    OpportunityArchived,
    ResearchRequested,
)

logger = structlog.get_logger(__name__)


class OpportunityPublisher:
    """Manages compiling and publishing domain events for trade opportunities to RabbitMQ."""

    def __init__(self, event_publisher: EventPublisher) -> None:
        self._event_publisher = event_publisher

    async def publish_created(self, opp: TradeOpportunity) -> None:
        """Publish OpportunityCreated event."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            OpportunityCreated(
                correlation_id=correlation_id,
                opportunity_id=str(opp.opportunity_id),
                instrument=opp.instrument,
                option=opp.option,
                strategy=opp.strategy,
                score=opp.score,
                priority=opp.priority,
                market_regime=opp.market_regime,
                reason=opp.reason,
                created_at=opp.created_at.isoformat(),
            )
        )
        logger.info("opportunity_created_event_published", opportunity_id=str(opp.opportunity_id))

    async def publish_rejected(self, opportunity_id: UUID, reason: str) -> None:
        """Publish OpportunityRejected event."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            OpportunityRejected(
                correlation_id=correlation_id,
                opportunity_id=str(opportunity_id),
                reason=reason,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_updated(
        self,
        opportunity_id: UUID,
        instrument: str,
        option: str,
        old_status: str,
        new_status: str,
    ) -> None:
        """Publish OpportunityUpdated event."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            OpportunityUpdated(
                correlation_id=correlation_id,
                opportunity_id=str(opportunity_id),
                instrument=instrument,
                option=option,
                old_status=old_status,
                new_status=new_status,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_archived(self, opportunity_id: UUID) -> None:
        """Publish OpportunityArchived event."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            OpportunityArchived(
                correlation_id=correlation_id,
                opportunity_id=str(opportunity_id),
                archived_at=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_research_requested(self, opp: TradeOpportunity) -> None:
        """Publish ResearchRequested event to trigger AI analysis."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            ResearchRequested(
                correlation_id=correlation_id,
                opportunity_id=str(opp.opportunity_id),
                instrument=opp.instrument,
                option=opp.option,
                priority=opp.priority,
                score=opp.score,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )
        logger.info("research_requested_event_published", opportunity_id=str(opp.opportunity_id))
        
        # Log to event store database as well
        # We can trigger this from the coordinator
