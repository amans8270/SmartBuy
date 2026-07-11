"""User approval events (SB-EVT-001)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class UserApprovalRequestedPayload(BaseModel):
    """Payload for UserApprovalRequested."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    approval_request_id: UUID
    symbol: str
    direction: str
    entry_price: float
    quantity: int
    reason: str
    expires_at: datetime


class UserApprovedPayload(BaseModel):
    """Payload for UserApproved."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    approval_request_id: UUID
    symbol: str
    approved_by: UUID
    approved_at: datetime


class UserRejectedPayload(BaseModel):
    """Payload for UserRejected."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    approval_request_id: UUID
    symbol: str
    rejected_by: UUID
    rejection_reason: str
    rejected_at: datetime


class ApprovalExpiredPayload(BaseModel):
    """Payload for ApprovalExpired."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    approval_request_id: UUID
    symbol: str
    expired_at: datetime


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------

_SOURCE_MODULE = "approval"


class UserApprovalRequested(DomainEvent):
    """Emitted when user approval is required before a trade can proceed."""

    approval_request_id: UUID
    symbol: str
    direction: str
    entry_price: float
    quantity: int
    reason: str
    expires_at: datetime

    event_name: str = Field(default="UserApprovalRequested")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = UserApprovalRequestedPayload(
            **{
                k: values[k]
                for k in UserApprovalRequestedPayload.model_fields
                if k in values
            },
        ).model_dump()
        return values


class UserApproved(DomainEvent):
    """Emitted when a user approves a pending trade."""

    approval_request_id: UUID
    symbol: str
    approved_by: UUID
    approved_at: datetime

    event_name: str = Field(default="UserApproved")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = UserApprovedPayload(
            **{k: values[k] for k in UserApprovedPayload.model_fields if k in values},
        ).model_dump()
        return values


class UserRejected(DomainEvent):
    """Emitted when a user rejects a pending trade."""

    approval_request_id: UUID
    symbol: str
    rejected_by: UUID
    rejection_reason: str
    rejected_at: datetime

    event_name: str = Field(default="UserRejected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = UserRejectedPayload(
            **{k: values[k] for k in UserRejectedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ApprovalExpired(DomainEvent):
    """Emitted when a pending approval request expires."""

    approval_request_id: UUID
    symbol: str
    expired_at: datetime

    event_name: str = Field(default="ApprovalExpired")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ApprovalExpiredPayload(
            **{k: values[k] for k in ApprovalExpiredPayload.model_fields if k in values},
        ).model_dump()
        return values


# New Payloads
class ApprovalCreatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    approval_id: UUID
    correlation_id: UUID
    symbol: str
    created_at: datetime

class ApprovalPendingPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    approval_id: UUID
    correlation_id: UUID
    symbol: str
    expires_at: datetime

class TradeApprovedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    approval_id: UUID
    correlation_id: UUID
    symbol: str
    approved_by: UUID
    approved_at: datetime

class TradeRejectedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    approval_id: UUID
    correlation_id: UUID
    symbol: str
    rejected_by: UUID
    rejection_reason: str
    rejected_at: datetime

class TradeExpiredPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    approval_id: UUID
    correlation_id: UUID
    symbol: str
    expired_at: datetime

class ApprovalArchivedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    approval_id: UUID
    correlation_id: UUID
    archived_at: datetime


# New Event classes
class ApprovalCreated(DomainEvent):
    approval_id: UUID
    correlation_id: UUID
    symbol: str
    created_at: datetime
    event_name: str = Field(default="ApprovalCreated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ApprovalCreatedPayload(
            **{k: values[k] for k in ApprovalCreatedPayload.model_fields if k in values},
        ).model_dump(mode="json")
        return values

class ApprovalPending(DomainEvent):
    approval_id: UUID
    correlation_id: UUID
    symbol: str
    expires_at: datetime
    event_name: str = Field(default="ApprovalPending")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ApprovalPendingPayload(
            **{k: values[k] for k in ApprovalPendingPayload.model_fields if k in values},
        ).model_dump(mode="json")
        return values

class TradeApproved(DomainEvent):
    approval_id: UUID
    correlation_id: UUID
    symbol: str
    approved_by: UUID
    approved_at: datetime
    event_name: str = Field(default="TradeApproved")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TradeApprovedPayload(
            **{k: values[k] for k in TradeApprovedPayload.model_fields if k in values},
        ).model_dump(mode="json")
        return values

class TradeRejected(DomainEvent):
    approval_id: UUID
    correlation_id: UUID
    symbol: str
    rejected_by: UUID
    rejection_reason: str
    rejected_at: datetime
    event_name: str = Field(default="TradeRejected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TradeRejectedPayload(
            **{k: values[k] for k in TradeRejectedPayload.model_fields if k in values},
        ).model_dump(mode="json")
        return values

class TradeExpired(DomainEvent):
    approval_id: UUID
    correlation_id: UUID
    symbol: str
    expired_at: datetime
    event_name: str = Field(default="TradeExpired")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TradeExpiredPayload(
            **{k: values[k] for k in TradeExpiredPayload.model_fields if k in values},
        ).model_dump(mode="json")
        return values

class ApprovalArchived(DomainEvent):
    approval_id: UUID
    correlation_id: UUID
    archived_at: datetime
    event_name: str = Field(default="ApprovalArchived")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ApprovalArchivedPayload(
            **{k: values[k] for k in ApprovalArchivedPayload.model_fields if k in values},
        ).model_dump(mode="json")
        return values

