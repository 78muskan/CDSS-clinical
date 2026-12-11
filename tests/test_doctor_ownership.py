
import pytest

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

import backend.db as db

from backend.routers.doctor_history import router


@pytest.fixture
def isolated(tmp_path, monkeypatch):

    monkeypatch.setattr(
        db,
        "DATABASE_PATH",
        tmp_path / "ownership_test.db"
    )

    db.init_db()

    result = {
        "question": "Synthetic clinical question",
        "answer": "Synthetic answer",
        "sources": [],
        "status": "generated",
        "model": "test",
        "latency": 0.1
    }

    first = db.save_query(
        result,
        owner_user_id=101
    )

    second = db.save_query(
        result,
        owner_user_id=202
    )

    legacy = db.save_query(result)

    return first, second, legacy


def test_history_isolation(isolated):

    first, second, legacy = isolated

    rows = db.get_owned_history(101)

    assert [row["id"] for row in rows] == [first]


def test_query_ownership(isolated):

    first, second, legacy = isolated

    assert db.get_owned_query(first, 101)
    assert db.get_owned_query(second, 101) is None
    assert db.get_owned_query(legacy, 101) is None


def test_search_isolation(isolated):

    first, second, legacy = isolated

    rows = db.get_owned_history(
        101,
        search="Synthetic"
    )

    assert len(rows) == 1
    assert rows[0]["id"] == first


def test_doctor_router_access(isolated):

    first, second, legacy = isolated

    app = FastAPI()

    # Test-only identity injection.
    # Production uses verified JWT identity.

    @app.middleware("http")
    async def identity(
        request: Request,
        call_next
    ):

        role = request.headers.get("test-role")

        if role:

            request.state.security_user = {
                "id": 101,
                "role": role
            }

        return await call_next(request)

    app.include_router(router)

    with TestClient(app) as client:

        doctor = {"test-role": "doctor"}

        response = client.get(
            "/doctor/history",
            headers=doctor
        )

        assert response.status_code == 200
        assert len(response.json()) == 1

        assert client.get(
            f"/doctor/history/{first}",
            headers=doctor
        ).status_code == 200

        assert client.get(
            f"/doctor/history/{second}",
            headers=doctor
        ).status_code == 404

        assert client.get(
            f"/doctor/history/{legacy}",
            headers=doctor
        ).status_code == 404

        assert client.get(
            f"/doctor/history/{second}/evidence",
            headers=doctor
        ).status_code == 404

        assert client.get(
            "/doctor/history",
            headers={"test-role": "researcher"}
        ).status_code == 403

        assert client.get(
            "/doctor/history"
        ).status_code == 401
