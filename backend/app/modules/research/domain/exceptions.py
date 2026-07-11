"""Research Department custom exceptions."""

class ResearchException(Exception):
    """Base exception for all research department failures."""
    pass


class SchedulerException(ResearchException):
    """Raised when orchestrator scheduling or timeout fails."""
    pass


class AgentException(ResearchException):
    """Raised when research agent execution fails."""
    pass


class AggregationException(ResearchException):
    """Raised when evidence graph compilation or consolidation fails."""
    pass


class ConflictException(ResearchException):
    """Raised when agent contradiction resolution logic fails."""
    pass


class ValidationException(ResearchException):
    """Raised when research validator constraints fail."""
    pass
