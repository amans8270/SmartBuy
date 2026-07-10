"""Base Pydantic models."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class SmartBuyModel(BaseModel):
    """Base model for shared application schemas."""

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class TimestampedModel(SmartBuyModel):
    """Base model carrying UTC timestamps."""

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime | None = None


class EntityModel(TimestampedModel):
    """Base model for entities with identity and optimistic version."""

    id: UUID = Field(default_factory=uuid4)
    version: int = Field(default=1, ge=1)
