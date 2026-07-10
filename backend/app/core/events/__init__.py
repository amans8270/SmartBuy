"""Core event package."""

from backend.app.core.events.event_bus import EventBus
from backend.app.core.events.metadata import current_event_metadata
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import (
    DeadLetterEntry,
    DeadLetterQueueRepository,
    EventStoreRepository,
)
from backend.app.core.events.subscriber import EventSubscriber, handle

__all__ = [
    "DeadLetterEntry",
    "DeadLetterQueueRepository",
    "EventBus",
    "EventPublisher",
    "EventStoreRepository",
    "EventSubscriber",
    "current_event_metadata",
    "handle",
]
