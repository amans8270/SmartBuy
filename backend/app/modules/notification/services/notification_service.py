"""Notification service managing persistence and live WebSockets."""

import asyncio
from typing import Optional
from uuid import UUID

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.modules.notification.domain.entities import Notification
from backend.app.modules.notification.repositories.notification_repository import NotificationRepository
from backend.app.modules.notification.services.event_mapper import EventMapper
from backend.app.modules.notification.services.ws_manager import ConnectionManager
from backend.app.shared.events.approval import UserApproved, UserRejected
from backend.app.shared.events.constitution import ConstitutionRejected
from backend.app.shared.events.decision import DecisionCompleted
from backend.app.shared.events.domain_event import DomainEvent
from backend.app.shared.events.execution import ExecutionCompleted
from backend.app.shared.events.position import PositionClosed, PositionOpened, StopLossMoved
from backend.app.shared.events.risk import RiskRejected
from backend.app.shared.events.strategy import SignalDetected
from backend.app.shared.events.llm import LLMFailoverOccurred

logger = structlog.get_logger(__name__)


class NotificationService(EventSubscriber):
    """Subscribes to high-importance workflow events, formats, persists, and streams them."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        notification_repository: NotificationRepository,
        ws_manager: ConnectionManager,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="notification",
        )
        self._repository = notification_repository
        self._ws_manager = ws_manager
        self._mapper = EventMapper()

    async def _handle_event(self, event: DomainEvent) -> None:
        """Map incoming domain event to notification and handle routing."""
        notification = self._mapper.map_event_to_notification(event)
        if notification is None:
            return

        # 1. Stream instantly over WebSocket synchronously in the current event loop for minimum latency
        await self._ws_manager.broadcast(notification)

        # 2. Write to PostgreSQL database in non-blocking background task
        asyncio.create_task(self._repository.save(notification))

    @handle(DecisionCompleted)
    async def on_decision_completed(self, event: DecisionCompleted) -> None:
        await self._handle_event(event)

    @handle(UserApproved)
    async def on_user_approved(self, event: UserApproved) -> None:
        await self._handle_event(event)

    @handle(UserRejected)
    async def on_user_rejected(self, event: UserRejected) -> None:
        await self._handle_event(event)

    @handle(ExecutionCompleted)
    async def on_execution_completed(self, event: ExecutionCompleted) -> None:
        await self._handle_event(event)

    @handle(PositionOpened)
    async def on_position_opened(self, event: PositionOpened) -> None:
        await self._handle_event(event)

    @handle(PositionClosed)
    async def on_position_closed(self, event: PositionClosed) -> None:
        await self._handle_event(event)

    @handle(StopLossMoved)
    async def on_stop_loss_moved(self, event: StopLossMoved) -> None:
        await self._handle_event(event)

    @handle(SignalDetected)
    async def on_signal_detected(self, event: SignalDetected) -> None:
        await self._handle_event(event)

    @handle(ConstitutionRejected)
    async def on_constitution_rejected(self, event: ConstitutionRejected) -> None:
        await self._handle_event(event)

    @handle(RiskRejected)
    async def on_risk_rejected(self, event: RiskRejected) -> None:
        await self._handle_event(event)

    @handle(LLMFailoverOccurred)
    async def on_llm_failover_occurred(self, event: LLMFailoverOccurred) -> None:
        await self._handle_event(event)

    # Database query wrappers
    async def get_unread_count(self) -> int:
        """Fetch total count of unread notifications."""
        return await self._repository.get_unread_count()

    async def get_all_notifications(self, limit: int = 50, offset: int = 0) -> list[Notification]:
        """Fetch list of notifications, paginated and sorted by DESC created_at."""
        return await self._repository.get_all(limit=limit, offset=offset)

    async def mark_as_read(self, notification_id: UUID) -> None:
        """Mark a notification as read in the database."""
        await self._repository.mark_as_read(notification_id)

    async def mark_all_as_read(self) -> None:
        """Bulk mark all unread notifications as read."""
        await self._repository.mark_all_as_read()
