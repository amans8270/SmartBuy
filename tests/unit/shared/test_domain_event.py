"""Domain event tests."""

import pytest
from backend.app.shared.events.domain_event import DomainEvent
from pydantic import ValidationError


def test_domain_event_routing_key() -> None:
    event = DomainEvent(
        event_type="SystemStarted",
        aggregate_id="smartbuy",
        aggregate_type="System_Core",
    )

    assert event.routing_key == "system.core.systemstarted"


def test_domain_event_is_immutable() -> None:
    event = DomainEvent(
        event_type="SystemStarted",
        aggregate_id="smartbuy",
        aggregate_type="system",
    )

    with pytest.raises(ValidationError):
        event.event_type = "SystemStopped"  # type: ignore[misc]
