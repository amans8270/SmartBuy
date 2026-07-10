"""Dependency resolver for finding execution order and avoiding duplicates."""

from typing import Any
from backend.app.modules.indicator_engine.exceptions import DependencyException
from backend.app.modules.indicator_engine.registry.indicator_registry import IndicatorRegistry


class DependencyResolver:
    """Resolves technical indicator calculation dependencies in topological order."""

    @classmethod
    def resolve(cls, target_indicators: list[str]) -> list[str]:
        """Resolve dependencies and return topological execution order.

        Raises:
            DependencyException: If there are cycles or missing dependencies.
        """
        visited: dict[str, int] = {}  # 0 = visiting, 1 = visited
        order: list[str] = []

        def dfs(name: str) -> None:
            # Check registry
            meta = IndicatorRegistry.get_metadata(name)
            if not meta:
                raise DependencyException(
                    f"Dependency '{name}' is not registered in the IndicatorRegistry."
                )

            state = visited.get(name)
            if state == 0:
                raise DependencyException(
                    f"Dependency cycle detected involving indicator '{name}'."
                )
            if state == 1:
                return

            visited[name] = 0
            for dep in meta.dependencies:
                dfs(dep)
            visited[name] = 1
            order.append(name)

        for name in target_indicators:
            dfs(name)

        return order
