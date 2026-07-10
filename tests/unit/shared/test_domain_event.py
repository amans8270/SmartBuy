"""Domain event tests."""

from uuid import uuid4

import pytest
from backend.app.shared.events.domain_event import DomainEvent
from backend.app.shared.events.market import TickReceived
from backend.app.shared.events.state_machine import StateEntered
from pydantic import ValidationError


def test_domain_event_routing_key() -> None:
    event = DomainEvent(
        event_name="ApplicationStarted",
        correlation_id=uuid4(),
        source_module="system",
    )

    assert event.routing_key == "system.applicationstarted"


def test_domain_event_is_immutable() -> None:
    event = DomainEvent(
        event_name="ApplicationStarted",
        correlation_id=uuid4(),
        source_module="system",
    )

    with pytest.raises(ValidationError):
        event.event_name = "ApplicationStopped"  # type: ignore[misc]


def test_domain_event_defaults() -> None:
    cid = uuid4()
    event = DomainEvent(
        event_name="TestEvent",
        correlation_id=cid,
        source_module="test_module",
    )

    assert event.event_id is not None
    assert event.event_version == "1.0"
    assert event.causation_id is None
    assert event.source_service is None
    assert event.aggregate_id is None
    assert event.payload == {}
    assert event.metadata == {}
    assert event.correlation_id == cid


def test_domain_event_to_event_store_dict() -> None:
    cid = uuid4()
    event = DomainEvent(
        event_name="TestEvent",
        correlation_id=cid,
        source_module="test_module",
        payload={"key": "value"},
    )

    d = event.to_event_store_dict()
    assert d["event_name"] == "TestEvent"
    assert d["source_module"] == "test_module"
    assert d["payload"] == {"key": "value"}
    assert "event_id" in d
    assert "timestamp" in d


def test_domain_event_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError):
        DomainEvent(
            event_name="TestEvent",
            correlation_id=uuid4(),
            source_module="test_module",
            unexpected_field="oops",
        )


def test_concrete_event_builds_payload() -> None:
    cid = uuid4()
    event = TickReceived(
        correlation_id=cid,
        source_module="market",
        symbol="NIFTY",
        price=24500.50,
        volume=1000,
        timestamp_ns=1752192000000000000,
    )

    assert event.event_name == "TickReceived"
    assert event.source_module == "market"
    assert event.payload["symbol"] == "NIFTY"
    assert event.payload["price"] == 24500.50
    assert event.payload["volume"] == 1000
    assert event.routing_key == "market.tickreceived"


def test_concrete_event_is_immutable() -> None:
    cid = uuid4()
    event = StateEntered(
        correlation_id=cid,
        source_module="state_machine",
        workflow_id="wf-1",
        state_name="analyzing",
    )

    with pytest.raises(ValidationError):
        event.state_name = "done"  # type: ignore[misc]
