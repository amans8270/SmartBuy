"""Trade review workflow events (SB-EVT-001)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent

_SOURCE_MODULE = "trade_review"


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class ReviewCreatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    review_id: UUID
    correlation_id: UUID
    symbol: str
    created_at: datetime


class ReviewUpdatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    review_id: UUID
    correlation_id: UUID
    status: str
    updated_at: datetime


class WatchSelectedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    review_id: UUID
    correlation_id: UUID
    symbol: str
    selected_at: datetime


class PaperTradeSelectedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    review_id: UUID
    correlation_id: UUID
    symbol: str
    selected_at: datetime


class ReviewExpiredPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    review_id: UUID
    correlation_id: UUID
    symbol: str
    expired_at: datetime


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------


class ReviewCreated(DomainEvent):
    """Emitted when a new trade review session is initialized."""

    review_id: UUID
    correlation_id: UUID
    symbol: str
    created_at: datetime

    event_name: str = Field(default="ReviewCreated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ReviewCreatedPayload(
            **{k: values[k] for k in ReviewCreatedPayload.model_fields if k in values},
        ).model_dump(mode="json")
        return values


class ReviewUpdated(DomainEvent):
    """Emitted when review workspace contents or status changes."""

    review_id: UUID
    correlation_id: UUID
    status: str
    updated_at: datetime

    event_name: str = Field(default="ReviewUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ReviewUpdatedPayload(
            **{k: values[k] for k in ReviewUpdatedPayload.model_fields if k in values},
        ).model_dump(mode="json")
        return values


class WatchSelected(DomainEvent):
    """Emitted when trader selects watch-only virtual tracking."""

    review_id: UUID
    correlation_id: UUID
    symbol: str
    selected_at: datetime

    event_name: str = Field(default="WatchSelected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = WatchSelectedPayload(
            **{k: values[k] for k in WatchSelectedPayload.model_fields if k in values},
        ).model_dump(mode="json")
        return values


class PaperTradeSelected(DomainEvent):
    """Emitted when trader selects virtual paper trading execution."""

    review_id: UUID
    correlation_id: UUID
    symbol: str
    selected_at: datetime

    event_name: str = Field(default="PaperTradeSelected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = PaperTradeSelectedPayload(
            **{k: values[k] for k in PaperTradeSelectedPayload.model_fields if k in values},
        ).model_dump(mode="json")
        return values


class ReviewExpired(DomainEvent):
    """Emitted when a pending trade review workspace expires without action."""

    review_id: UUID
    correlation_id: UUID
    symbol: str
    expired_at: datetime

    event_name: str = Field(default="ReviewExpired")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ReviewExpiredPayload(
            **{k: values[k] for k in ReviewExpiredPayload.model_fields if k in values},
        ).model_dump(mode="json")
        return values
