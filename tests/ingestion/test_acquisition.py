
import httpx

from unittest.mock import patch, MagicMock

from research_agent.discovery.models import SearchResult
from research_agent.core.models.resource import ResourceType
from research_agent.ingestion.acquisition import (
    acquire_resource,
    AcquisitionOptions,
    AcquisitionStatus,
)

from research_agent.application.ports.resource_storage import (
    StoredResource,
)

def make_resource_storage():
    storage = MagicMock()

    storage.store.return_value = StoredResource(
        storage_path="test-resource.pdf",
        content_hash="a" * 64,
    )

    return storage

def test_pdf_is_stored_without_extraction():
    original_url = "https://example.com/document.pdf"

    search_result = SearchResult(
        title="Example PDF",
        url=original_url,
    )

    fake_response = httpx.Response(
        status_code=200,
        request=httpx.Request("GET", original_url),
        headers={
            "content-type": "application/pdf",
        },
        content=b"%PDF-1.7 fake pdf content",
    )

    resource_storage = make_resource_storage()

    with patch(
            "research_agent.ingestion.acquisition.httpx.get",
            return_value=fake_response,
        ):

            result = acquire_resource(
                search_result=search_result,
                resource_storage=resource_storage,
                options=AcquisitionOptions(
                    store_original=True,
                    extract_content=True,
                ),
            )

    resource_storage.store.assert_called_once()

    assert result.status == AcquisitionStatus.UNSUPPORTED_EXTRACTION
    assert result.original_url == original_url
    assert result.final_url == original_url

    assert result.resource is not None
    assert result.resource.resource_type == ResourceType.PDF
    assert result.resource.storage_path == "test-resource.pdf"
    assert result.resource.content_hash == "a" * 64

    assert result.extracted_content is None

