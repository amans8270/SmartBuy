"""Registry for automatically registering indicators at startup."""

from typing import Any, Type
from pydantic import BaseModel, Field


class IndicatorMetadata(BaseModel):
    """Metadata representing a registered indicator."""

    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    inputs: list[str] = Field(default_factory=list)  # e.g., ["close", "volume"]
    required_history: int = Field(default=0, ge=0)
    timeframes: list[str] = Field(default_factory=lambda: ["1M", "5M", "15M", "DAILY"])
    dependencies: list[str] = Field(default_factory=list)
    output_schema: dict[str, str] = Field(default_factory=dict)  # field_name -> type_name


class IndicatorRegistry:
    """Central registry for quantitative technical indicators."""

    _registry: dict[str, IndicatorMetadata] = {}
    _calculators: dict[str, Type] = {}

    @classmethod
    def register(
        cls,
        name: str,
        version: str,
        inputs: list[str],
        required_history: int,
        timeframes: list[str],
        dependencies: list[str] | None = None,
        output_schema: dict[str, str] | None = None,
    ):
        """Decorator to register an indicator calculator class."""
        actual_deps = dependencies or []
        actual_schema = output_schema or {"value": "float"}

        def decorator(calculator_class: Type):
            metadata = IndicatorMetadata(
                name=name,
                version=version,
                inputs=inputs,
                required_history=required_history,
                timeframes=timeframes,
                dependencies=actual_deps,
                output_schema=actual_schema,
            )
            cls._registry[name] = metadata
            cls._calculators[name] = calculator_class
            return calculator_class

        return decorator

    @classmethod
    def get_metadata(cls, name: str) -> IndicatorMetadata | None:
        """Get registered metadata for an indicator."""
        return cls._registry.get(name)

    @classmethod
    def get_calculator(cls, name: str) -> Type | None:
        """Get the calculator class registered for an indicator."""
        return cls._calculators.get(name)

    @classmethod
    def list_indicators(cls) -> list[IndicatorMetadata]:
        """List metadata for all registered indicators."""
        return list(cls._registry.values())

    @classmethod
    def clear(cls) -> None:
        """Clear all registered indicators (primarily for testing)."""
        cls._registry.clear()
        cls._calculators.clear()
