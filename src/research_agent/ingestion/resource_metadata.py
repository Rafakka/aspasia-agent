
from research_agent.core.models.resource import Resource

from research_agent.ingestion.storage import RESOURCE_EXTENSIONS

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
