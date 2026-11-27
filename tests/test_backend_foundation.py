import pytest

from fastapi.testclient import TestClient

import backend.db as database
from backend.api import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Use an isolated database for automated tests."""

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "test_cdss.db"
    )

    with TestClient(app) as test_client:
        yield test_client


def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "application" in response.json()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "online"


def test_empty_question(client):
    response = client.post(
        "/ask",
        json={
            "question": "",
            "top_k": 5,
            "synthetic_or_deidentified": True
        }
    )

    assert response.status_code == 422


def test_whitespace_question(client):
    response = client.post(
        "/ask",
        json={
            "question": "     ",
            "top_k": 5,
            "synthetic_or_deidentified": True
        }
    )

    assert response.status_code == 422


def test_invalid_top_k(client):
    response = client.post(
        "/ask",
        json={
            "question": "Hypertension guidelines",
            "top_k": 100,
            "synthetic_or_deidentified": True
        }
    )

    assert response.status_code == 422


def test_missing_privacy_confirmation(client):
    response = client.post(
        "/ask",
        json={
            "question": "Hypertension guidelines",
            "top_k": 5
        }
    )

    assert response.status_code == 422


def test_empty_history(client):
    response = client.get("/history")

    assert response.status_code == 200
    assert response.json() == []


def test_missing_query(client):
    response = client.get("/history/999999")
    assert response.status_code == 404


def test_history_clear_requires_confirmation(client):
    response = client.delete("/history")
    assert response.status_code == 400


def test_invalid_feedback(client):
    response = client.post(
        "/feedback",
        json={
            "query_id": 1,
            "feedback": "invalid"
        }
    )

    assert response.status_code == 422


def test_database_persistence(client):
    record = {
        "question": "Synthetic persistence test",
        "answer": "Synthetic test response",
        "sources": [],
        "model": "test",
        "status": "insufficient_evidence",
        "latency": 0
    }

    query_id = database.save_query(record)

    response = client.get(f"/history/{query_id}")

    assert response.status_code == 200
    assert response.json()["question"] == record["question"]


def test_delete_query(client):
    query_id = database.save_query({
        "question": "Synthetic deletion test",
        "answer": "Test response",
        "sources": [],
        "status": "insufficient_evidence"
    })

    response = client.delete(f"/history/{query_id}")

    assert response.status_code == 200
    assert database.get_query(query_id) is None


def test_real_statistics(client):
    stats = database.get_query_statistics()

    assert stats["total_queries"] == 0
    assert stats["average_latency"] is None


def test_documents(client):
    response = client.get("/documents")

    assert response.status_code == 200
    assert isinstance(response.json(), list)
