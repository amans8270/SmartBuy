"""Base service interfaces."""

from typing import Protocol


class AsyncService(Protocol):
    """Async service lifecycle contract."""

    async def connect(self) -> None:
        """Connect or initialize the service."""

    async def close(self) -> None:
        """Close service resources."""
