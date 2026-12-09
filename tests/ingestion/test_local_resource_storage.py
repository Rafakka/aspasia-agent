

from uuid import uuid4

import pytest

from research_agent.application.ports.resource_storage import StoredResource
from research_agent.ingestion.storage import LocalResourceStorage


@pytest.fixture
def storage(tmp_path):
    return LocalResourceStorage(storage_root=tmp_path)


def test_store_returns_storage_metadata(storage):
    resource_id = uuid4()
    content = b"Aspasia resource content"

    result = storage.store(
        resource_id=resource_id,
        content=content,
        extension=".pdf",
    )

    assert isinstance(result, StoredResource)
    assert len(result.content_hash) == 64
    assert result.storage_path.endswith(".pdf")


def test_store_and_retrieve_preserves_content(storage):
    content = b"Original PDF content"

    stored = storage.store(
        resource_id=uuid4(),
        content=content,
        extension=".pdf",
    )

    retrieved = storage.retrieve(stored.storage_path)

    assert retrieved == content


def test_store_deduplicates_identical_content(storage):
    content = b"Same document content"

    first = storage.store(
        resource_id=uuid4(),
        content=content,
        extension=".pdf",
    )

    second = storage.store(
        resource_id=uuid4(),
        content=content,
        extension=".pdf",
    )

    assert first.content_hash == second.content_hash
    assert first.storage_path == second.storage_path

    files = list(storage.storage_root.iterdir())

    assert len(files) == 1


def test_exists_returns_true_for_stored_resource(storage):
    stored = storage.store(
        resource_id=uuid4(),
        content=b"Existing content",
        extension=".html",
    )

    assert storage.exists(stored.storage_path) is True


def test_exists_returns_false_for_missing_resource(storage):
    assert storage.exists("missing.pdf") is False


def test_store_rejects_empty_content(storage):
    with pytest.raises(ValueError, match="empty resource"):
        storage.store(
            resource_id=uuid4(),
            content=b"",
            extension=".pdf",
        )


@pytest.mark.parametrize(
    "extension",
    [
        "pdf",
        "../pdf",
        ".",
        ".pdf/../../evil",
        ".pdf.exe",
        "",
    ],
)
def test_store_rejects_invalid_extensions(storage, extension):
    with pytest.raises(ValueError, match="Invalid resource extension"):
        storage.store(
            resource_id=uuid4(),
            content=b"Some content",
            extension=extension,
        )


@pytest.mark.parametrize(
    "storage_path",
    [
        "../outside.pdf",
        "/outside.pdf",
        "folder/../../outside.pdf",
    ],
)
def test_retrieve_rejects_paths_outside_storage_root(
    storage,
    storage_path,
):
    with pytest.raises(ValueError):
        storage.retrieve(storage_path)


def test_exists_rejects_paths_outside_storage_root(
    storage,
):
    with pytest.raises(ValueError):
        storage.exists("../outside.pdf")

