"""Decision Department custom exceptions."""

class DecisionException(Exception):
    """Base exception for all decision department failures."""
    pass


class RecommendationException(DecisionException):
    """Raised when recommendation logic fails."""
    pass


class ProbabilityException(DecisionException):
    """Raised when historical probability engine fails."""
    pass


class ValidationException(DecisionException):
    """Raised when decision validation fails."""
    pass
