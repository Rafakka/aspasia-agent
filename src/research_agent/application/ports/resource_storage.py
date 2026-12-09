
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class StoredResource:
    """Metadata returned after storing resource content."""

    storage_path: str
    content_hash: str


class ResourceStorage(Protocol):
    """Port for storing and retrieving original resource content."""

    def store(
        self,
        resource_id: UUID,
        content: bytes,
        extension: str,
    ) -> StoredResource:
        """Store content and return its storage metadata."""
        ...

    def retrieve(self, storage_path: str) -> bytes:
        """Retrieve stored resource content."""
        ...

    def exists(self, storage_path: str) -> bool:
        """Check whether stored content exists."""
        ...

