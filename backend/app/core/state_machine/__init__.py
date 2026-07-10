"""Core state-machine package."""

from backend.app.core.state_machine.machine import StateMachine
from backend.app.core.state_machine.models import StateTransition, SystemState
from backend.app.core.state_machine.recovery import StateRecoveryService
from backend.app.core.state_machine.repository import StateRepository
from backend.app.core.state_machine.result import Result
from backend.app.core.state_machine.transitions import StateTransitionMatrix

__all__ = [
    "Result",
    "StateMachine",
    "StateRecoveryService",
    "StateRepository",
    "StateTransition",
    "StateTransitionMatrix",
    "SystemState",
]
