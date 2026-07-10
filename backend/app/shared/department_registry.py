"""DepartmentRegistry for tracking and retrieving AI coordinators."""

from typing import Any, Optional


class DepartmentRegistry:
    """Registry that holds references to the AI Layer coordinators (Decision, AI Risk, Mentor)."""

    def __init__(
        self,
        decision_coordinator: Optional[Any] = None,
        ai_coordinator: Optional[Any] = None,
        mentor_coordinator: Optional[Any] = None,
    ) -> None:
        self._decision = decision_coordinator
        self._ai_risk = ai_coordinator
        self._mentor = mentor_coordinator

    @property
    def decision_coordinator(self) -> Any:
        return self._decision

    @decision_coordinator.setter
    def decision_coordinator(self, value: Any) -> None:
        self._decision = value

    @property
    def ai_risk_coordinator(self) -> Any:
        return self._ai_risk

    @ai_risk_coordinator.setter
    def ai_risk_coordinator(self, value: Any) -> None:
        self._ai_risk = value

    @property
    def mentor_coordinator(self) -> Any:
        return self._mentor

    @mentor_coordinator.setter
    def mentor_coordinator(self, value: Any) -> None:
        self._mentor = value
