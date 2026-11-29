import json

import numpy as np
import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import retrieval

from backend.performance import monitor


class FakeEmbeddingModel:

    loads = 0

    encodes = 0

    def __init__(self, name):

        type(self).loads += 1

    def encode(
        self,
        questions,
        normalize_embeddings=True,
        convert_to_numpy=True
    ):

        type(self).encodes += 1

        return np.array(
            [[1.0, 0.0]],
            dtype=np.float32
        )


@pytest.fixture
def index(tmp_path, monkeypatch):

    retrieval.clear_index_cache()

    retrieval.load_model.cache_clear()

    FakeEmbeddingModel.loads = 0

    FakeEmbeddingModel.encodes = 0

    monkeypatch.setattr(
        retrieval,
        "INDEX_DIR",
        tmp_path
    )

    monkeypatch.setattr(
        retrieval,
        "SentenceTransformer",
        FakeEmbeddingModel
    )

    monkeypatch.setattr(
        retrieval,
        "CACHE_ENABLED",
        True
    )

    metadata = [
        {
            "source": "synthetic-a.pdf",
            "page": 1,
            "chunk_id": "a",
            "text": "Synthetic evidence A"
        },
        {
            "source": "synthetic-b.pdf",
            "page": 2,
            "chunk_id": "b",
            "text": "Synthetic evidence B"
        },
        {
            "source": "synthetic-c.pdf",
            "page": 3,
            "chunk_id": "c",
            "text": "Synthetic evidence C"
        }
    ]

    (tmp_path / "index_config.json").write_text(
        json.dumps(
            {"model": "fake-test-model"}
        ),
        encoding="utf-8"
    )

    (tmp_path / "metadata.json").write_text(
        json.dumps(metadata),
        encoding="utf-8"
    )

    np.save(
        tmp_path / "vectors.npy",
        np.array(
            [
                [1.0, 0.0],
                [0.6, 0.8],
                [0.0, 1.0]
            ],
            dtype=np.float32
        )
    )

    yield tmp_path

    retrieval.clear_index_cache()

    retrieval.load_model.cache_clear()


def test_correct_ranking(index):

    result = retrieval.semantic_search(
        "Synthetic query",
        top_k=3
    )

    assert [
        item["chunk_id"]
        for item in result
    ] == ["a", "b", "c"]


def test_repeated_query_cache(index):

    first = retrieval.semantic_search(
        "Synthetic query"
    )

    second = retrieval.semantic_search(
        "Synthetic query"
    )

    assert first == second

    assert FakeEmbeddingModel.encodes == 1

    assert retrieval.cache_status()[
        "retrieval_cache"
    ]["hits"] == 1


def test_model_reused(index):

    retrieval.semantic_search(
        "Question one"
    )

    retrieval.semantic_search(
        "Question two"
    )

    assert FakeEmbeddingModel.loads == 1


def test_top_k_reuses_ranking(index):

    first = retrieval.semantic_search(
        "Same query",
        top_k=3
    )

    second = retrieval.semantic_search(
        "Same query",
        top_k=1
    )

    assert second == first[:1]

    assert FakeEmbeddingModel.encodes == 1


def test_cache_bypass(index):

    with retrieval.bypass_retrieval_cache():

        retrieval.semantic_search(
            "Synthetic query"
        )

        retrieval.semantic_search(
            "Synthetic query"
        )

    assert FakeEmbeddingModel.encodes == 2

    assert retrieval.cache_status()[
        "retrieval_cache"
    ]["currsize"] == 0


def test_cached_and_uncached_equal(index):

    cached = retrieval.semantic_search(
        "Synthetic query"
    )

    with retrieval.bypass_retrieval_cache():

        uncached = retrieval.semantic_search(
            "Synthetic query"
        )

    assert cached == uncached


def test_cache_invalidation(index):

    retrieval.semantic_search(
        "Synthetic query"
    )

    old_hash = retrieval.cache_status()[
        "index_hash"
    ]

    path = index / "metadata.json"

    metadata = json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )

    metadata[0]["text"] = (
        "Updated synthetic evidence"
    )

    path.write_text(
        json.dumps(metadata),
        encoding="utf-8"
    )

    result = retrieval.semantic_search(
        "Synthetic query"
    )

    assert result[0]["text"] == (
        "Updated synthetic evidence"
    )

    assert retrieval.cache_status()[
        "index_hash"
    ] != old_hash


def test_index_manager_clear_interface(index):

    retrieval.semantic_search(
        "Synthetic query"
    )

    retrieval.load_index.cache_clear()

    status = retrieval.cache_status()

    assert status[
        "retrieval_cache"
    ]["currsize"] == 0

    assert status[
        "embedding_cache"
    ]["currsize"] == 0

    retrieval.semantic_search(
        "Synthetic query"
    )

    assert FakeEmbeddingModel.loads == 1

    assert FakeEmbeddingModel.encodes == 2


def test_mutation_does_not_change_cache(index):

    result = retrieval.semantic_search(
        "Synthetic query"
    )

    result[0]["text"] = "Modified"

    result = retrieval.semantic_search(
        "Synthetic query"
    )

    assert result[0]["text"] == (
        "Synthetic evidence A"
    )


def test_invalid_top_k(index):

    with pytest.raises(ValueError):

        retrieval.semantic_search(
            "Synthetic query",
            top_k=0
        )


def test_clear_query_cache(index):

    retrieval.semantic_search(
        "Synthetic query"
    )

    retrieval.clear_query_caches()

    retrieval.semantic_search(
        "Synthetic query"
    )

    assert FakeEmbeddingModel.encodes == 2


def test_cache_disabled(
    index,
    monkeypatch
):

    monkeypatch.setattr(
        retrieval,
        "CACHE_ENABLED",
        False
    )

    retrieval.semantic_search("Query")

    retrieval.semantic_search("Query")

    assert FakeEmbeddingModel.encodes == 2


def test_monitor_summary():

    result = monitor.summarize([
        {
            "latency_ms": 10,
            "status": 200
        },
        {
            "latency_ms": 30,
            "status": 404
        }
    ])

    assert result["requests"] == 2

    assert result["mean_ms"] == 20

    assert result["p95_ms"] == 30

    assert result["errors"] == 1


def test_monitor_empty_summary():

    result = monitor.summarize([])

    assert result["mean_ms"] is None

    assert result["p95_ms"] is None


def test_monitor_records_actual_request():

    app = FastAPI()

    @app.get("/history/{record_id}")
    def test_route(record_id: int):

        return {"id": record_id}

    with TestClient(
        monitor.PerformanceMiddleware(app)
    ) as client:

        response = client.get(
            "/history/12345"
        )

        assert response.status_code == 200

    sample = monitor.snapshot()

    latest = sample[
        "recent_requests"
    ][-1]

    assert latest["route"] == "history"

    assert latest["status"] == 200

    assert latest["latency_ms"] >= 0

    assert "12345" not in str(latest)


def test_performance_routes_protected():

    from backend.performance.router import router

    app = FastAPI()

    app.include_router(router)

    with TestClient(app) as client:

        assert client.get(
            "/performance/metrics"
        ).status_code == 401

        assert client.get(
            "/performance/cache"
        ).status_code == 401
