"""Event bus interface."""

from abc import ABC, abstractmethod

from backend.app.shared.events.domain_event import DomainEvent


class EventBus(ABC):
    """Abstract event bus interface for module communication."""

    @abstractmethod
    async def publish(self, event: DomainEvent) -> None:
        """Publish an event."""
