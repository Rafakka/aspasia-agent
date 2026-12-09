
import logging

from datetime import datetime, timezone
from enum import StrEnum

import httpx

import trafilatura

from pydantic import BaseModel

from research_agent.core.models.resource import Resource, ResourceType
from research_agent.ingestion.detector import detect_resource_type
from research_agent.ingestion.workers.html import extract_html
from research_agent.discovery.models import SearchResult

from research_agent.application.ports.resource_storage import ResourceStorage

from research_agent.ingestion.storage import get_file_extension

logger = logging.getLogger(__name__)


USER_AGENT = "Mozilla/5.0 (compatible; AspasiaResearchAgent/1.0)"
REQUEST_TIMEOUT = 30.0

def _fallback_download(url: str) -> bytes | None:
    """Attempt to download HTML using Trafilatura."""
    try:
        downloaded_html = trafilatura.fetch_url(url)

        if not downloaded_html:
            return None

        return downloaded_html.encode("utf-8")

    except Exception:
        logger.exception(
            "Trafilatura fallback failed: %s",
            url,
        )
        return None

class AcquisitionStatus(StrEnum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    UNSUPPORTED_EXTRACTION = "unsupported_extraction"


class AcquisitionOptions(BaseModel):
    """
    Controls the operations performed during acquisition.
    """

    store_original: bool = True
    extract_content: bool = True


class AcquisitionError(BaseModel):
    code: str
    message: str


class AcquisitionResult(BaseModel):
    """
    Represents the outcome of a resource acquisition operation.
    """

    status: AcquisitionStatus

    original_url: str | None = None
    final_url: str | None = None

    resource: Resource | None = None
    extracted_content: str | None = None
    error: AcquisitionError | None = None

    @property
    def succeeded(self) -> bool:
        return self.status in {
            AcquisitionStatus.SUCCESS,
            AcquisitionStatus.PARTIAL,
            AcquisitionStatus.UNSUPPORTED_EXTRACTION,
        }


def _build_acquisition_result(
    *,
    status: AcquisitionStatus,
    original_url: str | None,
    final_url: str | None = None,
    resource: Resource | None = None,
    extracted_content: str | None = None,
    error: AcquisitionError | None = None,
) -> AcquisitionResult:
    """
    Builds a consistent acquisition result.

    Preserves URL identity and any available acquisition data,
    regardless of the operation outcome.
    """
    if resource is not None:
        final_url = final_url or resource.url

    return AcquisitionResult(
        status=status,
        original_url=original_url,
        final_url=final_url,
        resource=resource,
        extracted_content=extracted_content,
        error=error,
    )

def _failure(
    code: str,
    message: str,
    resource: Resource | None = None,
    original_url: str | None = None,
    final_url: str | None = None,
) -> AcquisitionResult:
    return _build_acquisition_result(
        status=AcquisitionStatus.FAILED,
        original_url=original_url,
        final_url=final_url,
        resource=resource,
        error=AcquisitionError(
            code=code,
            message=message,
        ),
    )


def acquire_resource(
    search_result: SearchResult,
    resource_storage: ResourceStorage,
    options: AcquisitionOptions | None = None,
) -> AcquisitionResult:
    """
    Downloads, identifies, stores and optionally extracts a resource.

    HTML:
        Can be extracted with or without storing the original file.

    PDF:
        Can be downloaded and stored.
        Text extraction is not currently supported.

    Other formats:
        Can be stored, but extraction is not currently supported.
    """

    options = options or AcquisitionOptions()

    original_url = search_result.url

    if not options.store_original and not options.extract_content:
        return _failure(
            code="INVALID_OPTIONS",
            message=(
                "At least one operation must be requested: "
                "store_original or extract_content."
            ),
            original_url=original_url,
        )

    response = None
    # 1. Download resource.

    content = None
    final_url = None
    content_type = None

    try:
        response = httpx.get(
            original_url,
            follow_redirects=True,
            timeout=REQUEST_TIMEOUT,
            headers={"User-Agent": USER_AGENT},
        )

        final_url = str(response.url)
        response.raise_for_status()

        content = response.content
        content_type = response.headers.get("content-type")

    except httpx.HTTPError as exc:
        logger.warning(
            "Resource download failed: %s",
            search_result.url,
            exc_info=True,
        )

        content = _fallback_download(original_url)

        if content:
            final_url = original_url
            content_type = "text/html"

            logger.info(
                    "Resource recovered using Trafilatura: %s",
                    original_url,
                    )

        else:
            return _failure(
                code="DOWNLOAD_FAILED",
                message=str(exc),
                original_url=original_url,
                final_url=final_url,
            )

    if not content:
        return _failure(
            code="EMPTY_RESOURCE",
            message="The downloaded resource is empty.",
            original_url=original_url,
            final_url=final_url,
        )

    # 2. Detect resource type.
    try:
        resource_type = detect_resource_type(
            content=content,
            content_type=content_type,
            url=final_url,
        )

    except Exception as exc:
        logger.exception(
            "Resource detection failed: %s",
            final_url,
        )
        return _failure(
            code="RESOURCE_DETECTION_FAILED",
            message=str(exc),
            original_url=original_url,
            final_url=final_url,
        )

    # 3. Create resource metadata.
    resource = Resource(
        url=final_url,
        resource_type=resource_type,
        mime_type=content_type,
        acquired_at=datetime.now(timezone.utc),
    )

    # 4. Store original resource when requested.
    if options.store_original:
        try:
            stored_resource = resource_storage.store(
                resource_id=resource.id,
                content=content,
                extension=get_file_extension(resource),
            )

            resource = resource.model_copy(
                    update={
                        "content_hash": stored_resource.content_hash,
                        "storage_path": stored_resource.storage_path,
                        }
                    )

        except (OSError, ValueError) as exc:
            logger.exception(
                "Resource storage failed: %s",
                final_url,
            )
            return _failure(
                code="STORAGE_FAILED",
                message=str(exc),
                resource=resource,
                original_url=original_url,
                final_url=final_url,
            )

    # 5. Return immediately if extraction was not requested.
    if not options.extract_content:
        return _build_acquisition_result(
            status=AcquisitionStatus.SUCCESS,
            resource=resource,
            original_url=original_url,
            final_url=final_url,
        )

    # 6. PDF extraction is not implemented yet.
    if resource_type == ResourceType.PDF:
        if not options.store_original:
            return _build_acquisition_result(
                status=AcquisitionStatus.UNSUPPORTED_EXTRACTION,
                resource=resource,
                original_url=original_url,
                final_url=final_url,
                error=AcquisitionError(
                    code="PDF_EXTRACTION_UNSUPPORTED",
                    message=(
                        "PDF extraction is not currently supported. "
                        "Enable store_original to preserve the PDF "
                        "and make it available to the user."
                    ),
                ),
            )

        return _build_acquisition_result(
            status=AcquisitionStatus.UNSUPPORTED_EXTRACTION,
            original_url=original_url,
            final_url=final_url,
            resource=resource,
            error=AcquisitionError(
                code="PDF_EXTRACTION_UNSUPPORTED",
                message=(
                    "PDF extraction is not currently supported. "
                    f"The original file is available at: "
                    f"{resource.storage_path}"
                ),
            ),
        )

    # 7. Extract HTML content.
    if resource_type == ResourceType.HTML:
        try:
            extracted_content = extract_html(
                content=content,
                url=final_url,
            )

        except Exception as exc:
            logger.exception(
                "HTML extraction failed: %s",
                final_url,
            )
            return _build_acquisition_result(
                status=AcquisitionStatus.PARTIAL,
                resource=resource,
                original_url=original_url,
                final_url=final_url,
                error=AcquisitionError(
                    code="EXTRACTION_FAILED",
                    message=str(exc),
                ),
            )

        if not extracted_content:
            return _build_acquisition_result(
                status=AcquisitionStatus.PARTIAL,
                resource=resource,
                original_url=original_url,
                final_url=final_url,
                error=AcquisitionError(
                    code="EMPTY_EXTRACTION",
                    message=(
                        "The resource was acquired, but no "
                        "readable content could be extracted."
                    ),
                ),
            )

        return _build_acquisition_result(
            status=AcquisitionStatus.SUCCESS,
            original_url=original_url,
            final_url=final_url,
            resource=resource,
            extracted_content=extracted_content,
        )

    # 8. Other resource types are not extractable yet.
    return _build_acquisition_result(
        status=AcquisitionStatus.UNSUPPORTED_EXTRACTION,
        original_url=original_url,
        final_url=final_url,
        resource=resource,
        error=AcquisitionError(
            code="UNSUPPORTED_RESOURCE_TYPE",
            message=(
                "Content extraction is not currently supported "
                f"for resource type: {resource_type.value}."
            ),
        ),
    )

