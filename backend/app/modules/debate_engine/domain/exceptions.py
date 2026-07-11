"""Debate Engine custom exceptions."""

class DebateException(Exception):
    """Base exception for all debate engine failures."""
    pass


class AgentDebateException(DebateException):
    """Raised when debate agent execution or response parsing fails."""
    pass


class ConsensusException(DebateException):
    """Raised when consensus outcome evaluation fails."""
    pass


class ValidationException(DebateException):
    """Raised when debate validation constraints fail."""
    pass
