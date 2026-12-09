
import hashlib
import os
import re

from pathlib import Path
from uuid import UUID, uuid4

from research_agent.core.models.resource import Resource, ResourceType
from research_agent.application.ports.resource_storage import StoredResource


DEFAULT_STORAGE_DIR = Path("data/resources")

RESOURCE_EXTENSIONS = {
    ResourceType.HTML: ".html",
    ResourceType.PDF: ".pdf",
    ResourceType.SPREADSHEET: ".xlsx",
    ResourceType.IMAGE: ".img",
    ResourceType.OTHER: ".bin",
}


def get_storage_root() -> Path:
    """Return the configured local storage directory."""

    configured_path = os.getenv("ASPASIA_STORAGE_DIR")

    if configured_path:
        return Path(configured_path).expanduser().resolve()

    return DEFAULT_STORAGE_DIR.resolve()


def calculate_sha256(content: bytes) -> str:
    """Calculate the SHA-256 hash of the original resource."""

    return hashlib.sha256(content).hexdigest()


def get_file_extension(resource: Resource) -> str:
    """Determine a safe extension based on resource metadata."""

    mime_type = (
        (resource.mime_type or "")
        .split(";")[0]
        .strip()
        .lower()
    )

    mime_extensions = {
        "text/html": ".html",
        "application/xhtml+xml": ".xhtml",
        "application/pdf": ".pdf",
        "text/csv": ".csv",
        "application/csv": ".csv",
        "application/vnd.ms-excel": ".xls",
        (
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ): ".xlsx",
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/gif": ".gif",
        "image/webp": ".webp",
    }

    if mime_type in mime_extensions:
        return mime_extensions[mime_type]

    return RESOURCE_EXTENSIONS.get(
        resource.resource_type,
        ".bin",
    )


class LocalResourceStorage:
    """Local filesystem adapter for ResourceStorage."""

    def __init__(self, storage_root: Path | None = None):
        self.storage_root = (
            storage_root.resolve()
            if storage_root is not None
            else get_storage_root()
        )

    def store(
        self,
        resource_id: UUID,
        content: bytes,
        extension: str,
    ) -> StoredResource:
        """Store content using its SHA-256 hash as physical identity."""

        if not content:
            raise ValueError("Cannot store an empty resource.")

        if not re.fullmatch(r"\.[a-z0-9]{1,10}", extension):
            raise ValueError("Invalid resource extension.")

        content_hash = calculate_sha256(content)

        relative_path = Path(f"{content_hash}{extension}")
        absolute_path = self.storage_root / relative_path

        if not absolute_path.exists():
            self.storage_root.mkdir(parents=True, exist_ok=True)

            temporary_path = absolute_path.with_name(
                f"{absolute_path.name}.{uuid4().hex}.tmp"
            )

            try:
                temporary_path.write_bytes(content)

                try:
                    os.replace(temporary_path, absolute_path)

                except OSError:
                    if (
                        absolute_path.exists()
                        and absolute_path.read_bytes() == content
                    ):
                        temporary_path.unlink(missing_ok=True)
                    else:
                        raise

            finally:
                temporary_path.unlink(missing_ok=True)

        return StoredResource(
            storage_path=relative_path.as_posix(),
            content_hash=content_hash,
        )

    def retrieve(self, storage_path: str) -> bytes:
        """Retrieve content using its storage reference."""

        absolute_path = self._resolve_path(storage_path)

        return absolute_path.read_bytes()

    def exists(self, storage_path: str) -> bool:
        """Check whether a stored resource exists."""

        absolute_path = self._resolve_path(storage_path)

        return absolute_path.is_file()

    def _resolve_path(self, storage_path: str) -> Path:
        """Resolve a storage reference without allowing path traversal."""

        relative_path = Path(storage_path)

        if relative_path.is_absolute():
            raise ValueError("Absolute storage paths are not allowed.")

        absolute_path = (
            self.storage_root / relative_path
        ).resolve()

        if not absolute_path.is_relative_to(self.storage_root):
            raise ValueError("Storage path escapes the storage root.")

        return absolute_path

