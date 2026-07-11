"""Publisher for Research Department events."""

from uuid import UUID, uuid4
from datetime import datetime, timezone
from typing import List
import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.research.domain.entities import Evidence, EvidenceGraph
from backend.app.shared.events.research import (
    ResearchStarted,
    AgentStarted,
    AgentCompleted,
    EvidenceCreated,
    EvidenceGraphCompleted,
    ResearchCompleted,
)

logger = structlog.get_logger(__name__)


class ResearchPublisher:
    """Publishes research workflows and multi-agent coordination events to RabbitMQ."""

    def __init__(self, event_publisher: EventPublisher) -> None:
        self._event_publisher = event_publisher

    async def publish_started(self, session_id: UUID, opportunity_id: UUID, selected_agents: List[str]) -> None:
        """Publish ResearchStarted event."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            ResearchStarted(
                correlation_id=correlation_id,
                session_id=str(session_id),
                opportunity_id=str(opportunity_id),
                selected_agents=selected_agents,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_agent_started(self, session_id: UUID, agent_name: str) -> None:
        """Publish AgentStarted event."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            AgentStarted(
                correlation_id=correlation_id,
                session_id=str(session_id),
                agent_name=agent_name,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_agent_completed(
        self,
        session_id: UUID,
        agent_name: str,
        finding: str,
        confidence: float,
    ) -> None:
        """Publish AgentCompleted event."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            AgentCompleted(
                correlation_id=correlation_id,
                session_id=str(session_id),
                agent_name=agent_name,
                finding=finding,
                confidence=confidence,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_evidence_created(self, session_id: UUID, ev: Evidence) -> None:
        """Publish EvidenceCreated event."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            EvidenceCreated(
                correlation_id=correlation_id,
                session_id=str(session_id),
                agent_name=ev.agent,
                finding=ev.finding,
                confidence=ev.confidence,
                weight=ev.weight,
                importance=ev.importance.value,
                reasoning=ev.reasoning,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_graph_completed(self, session_id: UUID, graph: EvidenceGraph) -> None:
        """Publish EvidenceGraphCompleted event."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            EvidenceGraphCompleted(
                correlation_id=correlation_id,
                session_id=str(session_id),
                nodes=graph.nodes,
                edges=graph.edges,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    async def publish_research_completed(
        self,
        symbol: str,
        analyses_completed: List[str],
        overall_signal: str,
        overall_confidence: float,
    ) -> None:
        """Publish final ResearchCompleted event for downstream modules."""
        correlation_id = uuid4()
        await self._event_publisher.publish(
            ResearchCompleted(
                correlation_id=correlation_id,
                symbol=symbol,
                analyses_completed=analyses_completed,
                overall_signal=overall_signal,
                overall_confidence=overall_confidence,
            )
        )
        logger.info("research_completed_event_published", symbol=symbol, overall_confidence=overall_confidence)
