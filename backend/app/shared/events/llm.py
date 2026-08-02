"""LLM failover and error domain events."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


class LLMFailoverOccurredPayload(BaseModel):
    """Payload for LLMFailoverOccurred."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    scope_name: str
    failed_provider: str
    failed_model: str
    error_reason: str
    new_provider: str
    new_model: str


class LLMFailoverOccurred(DomainEvent):
    """Emitted when an LLM provider encounters an error and switches to a fallback provider."""

    scope_name: str
    failed_provider: str
    failed_model: str
    error_reason: str
    new_provider: str
    new_model: str

    event_name: str = Field(default="LLMFailoverOccurred")
    source_module: str = Field(default="llm")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = LLMFailoverOccurredPayload(
            **{k: values[k] for k in LLMFailoverOccurredPayload.model_fields if k in values},
        ).model_dump()
        return values
