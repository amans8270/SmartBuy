"""Identifier utilities."""

from uuid import uuid4


def new_uuid_string() -> str:
    """Return a UUID4 string."""

    return str(uuid4())
