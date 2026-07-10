"""Allowed SmartBuy state transitions."""

from types import MappingProxyType

from backend.app.core.state_machine.models import SystemState
from backend.app.core.state_machine.result import Result

_ALLOWED_TRANSITIONS = MappingProxyType(
    {
        SystemState.INITIALIZATION: (SystemState.PRE_MARKET,),
        SystemState.PRE_MARKET: (SystemState.MARKET_ANALYSIS,),
        SystemState.MARKET_ANALYSIS: (
            SystemState.SIGNAL_CANDIDATE,
            SystemState.PRE_MARKET,
        ),
        SystemState.SIGNAL_CANDIDATE: (
            SystemState.RESEARCH_COMPLETE,
            SystemState.MARKET_ANALYSIS,
        ),
        SystemState.RESEARCH_COMPLETE: (
            SystemState.DECISION_PENDING,
            SystemState.MARKET_ANALYSIS,
        ),
        SystemState.DECISION_PENDING: (
            SystemState.RISK_VALIDATION,
            SystemState.MARKET_ANALYSIS,
        ),
        SystemState.RISK_VALIDATION: (
            SystemState.CONSTITUTION_VALIDATION,
            SystemState.DECISION_PENDING,
            SystemState.MARKET_ANALYSIS,
        ),
        SystemState.CONSTITUTION_VALIDATION: (
            SystemState.USER_APPROVAL,
            SystemState.RISK_VALIDATION,
            SystemState.DECISION_PENDING,
        ),
        SystemState.USER_APPROVAL: (
            SystemState.ORDER_EXECUTION,
            SystemState.DECISION_PENDING,
            SystemState.PRE_MARKET,
        ),
        SystemState.ORDER_EXECUTION: (
            SystemState.POSITION_ACTIVE,
            SystemState.USER_APPROVAL,
            SystemState.POSITION_EXIT,
        ),
        SystemState.POSITION_ACTIVE: (
            SystemState.POSITION_MANAGEMENT,
            SystemState.POSITION_EXIT,
        ),
        SystemState.POSITION_MANAGEMENT: (
            SystemState.POSITION_ACTIVE,
            SystemState.POSITION_EXIT,
        ),
        SystemState.POSITION_EXIT: (
            SystemState.POST_TRADE_ANALYSIS,
            SystemState.POSITION_MANAGEMENT,
        ),
        SystemState.POST_TRADE_ANALYSIS: (
            SystemState.PRE_MARKET,
            SystemState.MARKET_ANALYSIS,
        ),
    },
)


class StateTransitionMatrix:
    """Immutable transition matrix for SmartBuy workflows."""

    allowed_transitions = _ALLOWED_TRANSITIONS

    def is_valid_transition(self, from_state: SystemState, to_state: SystemState) -> bool:
        """Return whether a transition is allowed."""

        return to_state in self.allowed_transitions.get(from_state, ())

    def get_allowed_transitions(self, state: SystemState) -> list[SystemState]:
        """Return allowed next states for a state."""

        return list(self.allowed_transitions.get(state, ()))

    def validate_transition(
        self,
        from_state: SystemState,
        to_state: SystemState,
    ) -> Result[bool, str]:
        """Validate a transition and return a typed result."""

        if self.is_valid_transition(from_state, to_state):
            return Result.ok(True)
        allowed = ", ".join(state.value for state in self.get_allowed_transitions(from_state))
        return Result.fail(
            False,
            f"Invalid transition from {from_state.value} to {to_state.value}; allowed: {allowed}",
        )
