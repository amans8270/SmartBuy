"""Constitution API schemas."""

from pydantic import BaseModel, ConfigDict

from backend.app.modules.constitution.domain.entities import (
    ConstitutionResult,
    ValidationContext,
)
from backend.app.modules.constitution.domain.enums import RuleCategory


class ImmutableRuleRead(BaseModel):
    """Static immutable constitution rule description."""

    model_config = ConfigDict(frozen=True)

    rule_id: str
    category: RuleCategory
    description: str


class AuditPlaceholderRead(BaseModel):
    """Placeholder audit response."""

    model_config = ConfigDict(frozen=True)

    status: str
    message: str


__all__ = [
    "AuditPlaceholderRead",
    "ConstitutionResult",
    "ImmutableRuleRead",
    "ValidationContext",
]
