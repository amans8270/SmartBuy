"""Trade Opportunity Engine exception definitions."""

class OpportunityException(Exception):
    """Base exception for all Trade Opportunity Engine errors."""
    pass


class DuplicateException(OpportunityException):
    """Raised when a duplicated opportunity candidate is filtered out."""
    pass


class ValidationException(OpportunityException):
    """Raised when structural or timeframe validation checks fail."""
    pass


class DetectorException(OpportunityException):
    """Raised when an asynchronous detector process fails."""
    pass


class PriorityException(OpportunityException):
    """Raised when opportunity priority sorting or categorization fails."""
    pass
