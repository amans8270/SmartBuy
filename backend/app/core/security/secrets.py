"""Security utility functions."""


def redact_secret(value: str | None, visible_suffix: int = 4) -> str:
    """Redact a secret while retaining a diagnostic suffix."""

    if value is None:
        return ""
    if len(value) <= visible_suffix:
        return "*" * len(value)
    return f"{'*' * (len(value) - visible_suffix)}{value[-visible_suffix:]}"
