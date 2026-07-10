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
