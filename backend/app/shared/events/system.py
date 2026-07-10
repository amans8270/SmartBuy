"""System lifecycle events (SB-EVT-001)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class ApplicationStartedPayload(BaseModel):
    """Payload for ApplicationStarted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    app_name: str
    app_version: str
    environment: str
    startup_timestamp: datetime


class ApplicationStoppedPayload(BaseModel):
    """Payload for ApplicationStopped."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    app_name: str
    reason: str = "graceful_shutdown"
    uptime_seconds: float


class ModuleRegisteredPayload(BaseModel):
    """Payload for ModuleRegistered."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    module_name: str
    module_version: str
    dependencies: list[str] = Field(default_factory=list)


class HealthChangedPayload(BaseModel):
    """Payload for HealthChanged."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    component: str
    previous_status: str
    new_status: str
    details: dict[str, Any] = Field(default_factory=dict)


class ConfigurationReloadedPayload(BaseModel):
    """Payload for ConfigurationReloaded."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source: str
    changed_keys: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------

_SOURCE_MODULE = "system"


class ApplicationStarted(DomainEvent):
    """Emitted when the SmartBuy application finishes starting."""

    app_name: str
    app_version: str
    environment: str
    startup_timestamp: datetime

    event_name: str = Field(default="ApplicationStarted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        payload_fields = ApplicationStartedPayload.model_fields
        values["payload"] = ApplicationStartedPayload(
            **{k: values[k] for k in payload_fields if k in values},
        ).model_dump()
        return values


class ApplicationStopped(DomainEvent):
    """Emitted when the SmartBuy application is shutting down."""

    app_name: str
    reason: str = "graceful_shutdown"
    uptime_seconds: float

    event_name: str = Field(default="ApplicationStopped")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        payload_fields = ApplicationStoppedPayload.model_fields
        values["payload"] = ApplicationStoppedPayload(
            **{k: values[k] for k in payload_fields if k in values},
        ).model_dump()
        return values


class ModuleRegistered(DomainEvent):
    """Emitted when a module is registered into the container."""

    module_name: str
    module_version: str
    dependencies: list[str] = Field(default_factory=list)

    event_name: str = Field(default="ModuleRegistered")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        payload_fields = ModuleRegisteredPayload.model_fields
        values["payload"] = ModuleRegisteredPayload(
            **{k: values[k] for k in payload_fields if k in values},
        ).model_dump()
        return values


class HealthChanged(DomainEvent):
    """Emitted when a dependency health status changes."""

    component: str
    previous_status: str
    new_status: str
    details: dict[str, Any] = Field(default_factory=dict)

    event_name: str = Field(default="HealthChanged")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        payload_fields = HealthChangedPayload.model_fields
        values["payload"] = HealthChangedPayload(
            **{k: values[k] for k in payload_fields if k in values},
        ).model_dump()
        return values


class ConfigurationReloaded(DomainEvent):
    """Emitted when runtime configuration is reloaded."""

    source: str
    changed_keys: list[str] = Field(default_factory=list)

    event_name: str = Field(default="ConfigurationReloaded")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        payload_fields = ConfigurationReloadedPayload.model_fields
        values["payload"] = ConfigurationReloadedPayload(
            **{k: values[k] for k in payload_fields if k in values},
        ).model_dump()
        return values
