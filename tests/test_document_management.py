import json
import uuid

import numpy as np
import pymupdf
import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.utils.file_validation import (
    validate_filename,
    validate_pdf,
    check_duplicate,
    MAX_FILE_SIZE
)

from backend.services.index_service import (
    IndexManager,
    DATA_FOLDERS
)

from backend.routers.documents import (
    create_document_router
)


def create_pdf(text: str = "Synthetic software test document"):

    with pymupdf.open() as document:

        page = document.new_page()

        if text:
            page.insert_text(
                (72, 72),
                text
            )

        return document.tobytes()


@pytest.fixture
def manager(tmp_path):

    root = tmp_path / "project"

    for folder in DATA_FOLDERS:

        directory = root / "data" / folder

        directory.mkdir(
            parents=True,
            exist_ok=True
        )

    raw = root / "data" / "raw"

    (raw / "example.pdf").write_bytes(
        create_pdf()
    )

    return IndexManager(
        root,
        tmp_path / "backups"
    )


@pytest.fixture
def client(manager):

    app = FastAPI()

    app.include_router(
        create_document_router(manager)
    )

    with TestClient(app) as test_client:
        yield test_client


def test_valid_pdf():

    info = validate_pdf(
        "guideline.pdf",
        create_pdf()
    )

    assert info["pages"] == 1
    assert len(info["sha256"]) == 64


@pytest.mark.parametrize(
    "filename",
    [
        "../guideline.pdf",
        "folder/guideline.pdf",
        "CON.pdf",
        "document.exe"
    ]
)
def test_unsafe_filename(filename):

    with pytest.raises(ValueError):

        validate_filename(filename)


def test_invalid_pdf():

    with pytest.raises(ValueError):

        validate_pdf(
            "invalid.pdf",
            b"This is not a PDF"
        )


def test_empty_upload():

    with pytest.raises(ValueError):

        validate_pdf(
            "empty.pdf",
            b""
        )


def test_no_extractable_text():

    with pytest.raises(ValueError):

        validate_pdf(
            "blank.pdf",
            create_pdf("")
        )


def test_oversized_pdf():

    content = b"%PDF-" + b"x" * MAX_FILE_SIZE

    with pytest.raises(ValueError):

        validate_pdf(
            "large.pdf",
            content
        )


def test_duplicate_content(manager):

    data = (
        manager.raw_dir / "example.pdf"
    ).read_bytes()

    info = validate_pdf(
        "another-name.pdf",
        data
    )

    with pytest.raises(FileExistsError):

        check_duplicate(
            manager.raw_dir,
            "another-name.pdf",
            info["sha256"]
        )


def test_document_listing(client):

    response = client.get(
        "/document-manager"
    )

    assert response.status_code == 200

    documents = response.json()

    assert len(documents) == 1

    assert documents[0]["name"] == "example.pdf"

    assert documents[0]["status"] == "not_indexed"


def test_idle_index_status(client):

    response = client.get(
        "/document-manager/status"
    )

    assert response.status_code == 200

    assert response.json()["state"] == "idle"


def test_preview(client):

    response = client.get(
        "/document-manager/preview",
        params={"name": "example.pdf"}
    )

    assert response.status_code == 200

    assert response.headers[
        "content-type"
    ].startswith("application/pdf")

    assert response.content.startswith(
        b"%PDF-"
    )


def test_missing_preview(client):

    response = client.get(
        "/document-manager/preview",
        params={"name": "missing.pdf"}
    )

    assert response.status_code == 404


def test_upload_requires_confirmation(client):

    response = client.post(
        "/document-manager/upload",
        params={
            "filename": "example2.pdf"
        },
        content=create_pdf(),
        headers={
            "Content-Type": "application/pdf"
        }
    )

    assert response.status_code == 422


def test_invalid_upload_api(client):

    response = client.post(
        "/document-manager/upload",
        params={
            "filename": "invalid.pdf",
            "public_guideline": True
        },
        content=b"Invalid content",
        headers={
            "Content-Type": "application/pdf"
        }
    )

    assert response.status_code == 400


def test_duplicate_upload_api(client, manager):

    data = (
        manager.raw_dir / "example.pdf"
    ).read_bytes()

    response = client.post(
        "/document-manager/upload",
        params={
            "filename": "duplicate.pdf",
            "public_guideline": True
        },
        content=data,
        headers={
            "Content-Type": "application/pdf"
        }
    )

    assert response.status_code == 409


def test_unapproved_browser_origin(client):

    response = client.post(
        "/document-manager/reindex",
        headers={
            "Origin": "https://unapproved.example"
        }
    )

    assert response.status_code == 403


def test_deletion_requires_confirmation(client):

    response = client.delete(
        "/document-manager",
        params={"name": "example.pdf"}
    )

    assert response.status_code == 400


def test_last_document_protected(client):

    response = client.delete(
        "/document-manager",
        params={
            "name": "example.pdf",
            "confirm": True
        }
    )

    assert response.status_code == 409


def test_failed_publication_rollback(manager):

    job_id = uuid.uuid4().hex

    staged = (
        manager.workspace
        / job_id
        / "stage"
        / "data"
    )

    # Save identifiable synthetic markers in the original folders.
    for name in DATA_FOLDERS:

        original = manager.data_dir / name

        (original / "original.txt").write_text(
            name,
            encoding="utf-8"
        )

        # Deliberately omit the final replacement folder.
        if name != "embeddings":

            replacement = staged / name

            replacement.mkdir(
                parents=True
            )

            (replacement / "replacement.txt").write_text(
                "new",
                encoding="utf-8"
            )

    cache_refreshes = []

    with pytest.raises(Exception):

        manager.publish(
            job_id,
            staged,
            lambda: cache_refreshes.append(True)
        )

    # All original folders must have been restored.
    for name in DATA_FOLDERS:

        assert (
            manager.data_dir
            / name
            / "original.txt"
        ).read_text(
            encoding="utf-8"
        ) == name

    assert not manager.journal.exists()

    assert cache_refreshes


def test_interrupted_publication_recovery(manager):

    job_id = uuid.uuid4().hex

    previous = (
        manager.workspace
        / job_id
        / "previous"
    )

    previous.mkdir(parents=True)

    manager.write_journal(
        job_id,
        committed=False
    )

    manager.raw_dir.rename(
        previous / "raw"
    )

    manager.raw_dir.mkdir()

    (
        manager.raw_dir / "replacement.pdf"
    ).write_bytes(create_pdf())

    assert manager.recover() is True

    assert (
        manager.raw_dir / "example.pdf"
    ).exists()

    assert not (
        manager.raw_dir / "replacement.pdf"
    ).exists()

    assert not manager.journal.exists()


def test_index_validation(manager):

    index = (
        manager.data_dir / "embeddings"
    )

    metadata = [
        {
            "source": "example.pdf",
            "page": 1,
            "text": "Synthetic test evidence"
        }
    ]

    (index / "metadata.json").write_text(
        json.dumps(metadata),
        encoding="utf-8"
    )

    (index / "index_config.json").write_text(
        json.dumps({"model": "test-model"}),
        encoding="utf-8"
    )

    np.save(
        index / "vectors.npy",
        np.array(
            [[1.0, 0.0]],
            dtype=np.float32
        )
    )

    manager.validate_index(
        manager.data_dir,
        "test-model"
    )

    # An impossible page number must be rejected.
    metadata[0]["page"] = 999

    (index / "metadata.json").write_text(
        json.dumps(metadata),
        encoding="utf-8"
    )

    with pytest.raises(ValueError):

        manager.validate_index(
            manager.data_dir,
            "test-model"
        )
