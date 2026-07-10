"""Repository pattern base interfaces."""

from typing import Protocol, TypeVar

EntityT = TypeVar("EntityT")
IdentifierT = TypeVar("IdentifierT", contravariant=True)


class AsyncRepository(Protocol[EntityT, IdentifierT]):
    """Generic asynchronous repository contract."""

    async def get(self, identifier: IdentifierT) -> EntityT | None:
        """Return an entity by identifier."""

    async def add(self, entity: EntityT) -> EntityT:
        """Persist a new entity."""

    async def list(self, *, limit: int = 100, offset: int = 0) -> list[EntityT]:
        """Return a paged list of entities."""

    async def delete(self, identifier: IdentifierT) -> None:
        """Delete an entity by identifier."""
