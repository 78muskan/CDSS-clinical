import pymupdf

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.routers.documents import (
    create_document_router
)

from backend.services.index_service import (
    IndexManager
)


def pdf_bytes():

    with pymupdf.open() as document:

        page = document.new_page()

        page.insert_text(
            (72, 72),
            "Synthetic software testing document."
        )

        return document.tobytes()


def make_client(tmp_path, monkeypatch):

    root = tmp_path / "application"

    (root / "data" / "raw").mkdir(
        parents=True
    )

    manager = IndexManager(
        root,
        workspace=tmp_path / "recovery"
    )

    calls = []

    def fake_start(**kwargs):

        calls.append(kwargs)

        return {
            "job_id": "synthetic-job",
            "state": "running"
        }

    monkeypatch.setattr(
        manager,
        "start",
        fake_start
    )

    app = FastAPI()

    app.include_router(
        create_document_router(manager)
    )

    return TestClient(app), calls


def test_valid_pdf_upload(tmp_path, monkeypatch):

    client, calls = make_client(
        tmp_path,
        monkeypatch
    )

    with client:

        response = client.post(
            "/document-manager/upload",
            params={
                "filename": "synthetic.pdf",
                "public_guideline": True
            },
            content=pdf_bytes(),
            headers={
                "Content-Type": "application/pdf"
            }
        )

    assert response.status_code == 202

    assert len(calls) == 1

    assert calls[0]["operation"] == "upload"


def test_upload_confirmation_required(
    tmp_path,
    monkeypatch
):

    client, calls = make_client(
        tmp_path,
        monkeypatch
    )

    with client:

        response = client.post(
            "/document-manager/upload",
            params={
                "filename": "synthetic.pdf",
                "public_guideline": False
            },
            content=pdf_bytes(),
            headers={
                "Content-Type": "application/pdf"
            }
        )

    assert response.status_code == 422

    assert not calls


def test_invalid_pdf_rejected(tmp_path, monkeypatch):

    client, calls = make_client(
        tmp_path,
        monkeypatch
    )

    with client:

        response = client.post(
            "/document-manager/upload",
            params={
                "filename": "invalid.pdf",
                "public_guideline": True
            },
            content=b"Not a PDF",
            headers={
                "Content-Type": "application/pdf"
            }
        )

    assert response.status_code == 400

    assert not calls


def test_wrong_content_type(tmp_path, monkeypatch):

    client, calls = make_client(
        tmp_path,
        monkeypatch
    )

    with client:

        response = client.post(
            "/document-manager/upload",
            params={
                "filename": "synthetic.pdf",
                "public_guideline": True
            },
            content=pdf_bytes(),
            headers={
                "Content-Type": "text/plain"
            }
        )

    assert response.status_code == 415

    assert not calls


def test_unsafe_filename(tmp_path, monkeypatch):

    client, calls = make_client(
        tmp_path,
        monkeypatch
    )

    with client:

        response = client.post(
            "/document-manager/upload",
            params={
                "filename": "../synthetic.pdf",
                "public_guideline": True
            },
            content=pdf_bytes(),
            headers={
                "Content-Type": "application/pdf"
            }
        )

    assert response.status_code == 400

    assert not calls
