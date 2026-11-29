import json
import shutil
import uuid

import numpy as np
import pymupdf
import pytest

from backend import retrieval

from backend.services.index_service import (
    IndexManager,
    DATA_FOLDERS
)


class FakeModel:

    def __init__(self, name):
        pass

    def encode(self, texts, **kwargs):

        return np.array([
            [1.0, 0.0] for _ in texts
        ], dtype=np.float32)


def create_index(data, text):

    for folder in DATA_FOLDERS:

        (data / folder).mkdir(
            parents=True,
            exist_ok=True
        )

    with pymupdf.open() as pdf:

        page = pdf.new_page()

        page.insert_text(
            (72, 72),
            text
        )

        pdf.save(
            data / "raw" / "synthetic.pdf"
        )

    directory = data / "embeddings"

    (directory / "index_config.json").write_text(
        json.dumps({
            "model": "synthetic-test-model"
        }),
        encoding="utf-8"
    )

    (directory / "metadata.json").write_text(
        json.dumps([
            {
                "source": "synthetic.pdf",
                "page": 1,
                "chunk_id": 1,
                "text": text
            }
        ]),
        encoding="utf-8"
    )

    np.save(
        directory / "vectors.npy",
        np.array(
            [[1.0, 0.0]],
            dtype=np.float32
        )
    )


@pytest.fixture
def index_environment(tmp_path, monkeypatch):

    root = tmp_path / "application"

    root.mkdir()

    data = root / "data"

    create_index(
        data,
        "Original synthetic evidence"
    )

    manager = IndexManager(
        root,
        workspace=tmp_path / "recovery"
    )

    retrieval.clear_index_cache()

    retrieval.load_model.cache_clear()

    monkeypatch.setattr(
        retrieval,
        "INDEX_DIR",
        data / "embeddings"
    )

    monkeypatch.setattr(
        retrieval,
        "SentenceTransformer",
        FakeModel
    )

    monkeypatch.setattr(
        retrieval,
        "CACHE_ENABLED",
        True
    )

    yield manager

    retrieval.clear_index_cache()

    retrieval.load_model.cache_clear()


def staged_index(manager, text):

    job = uuid.uuid4().hex

    stage = (
        manager.workspace
        / job
        / "stage"
        / "data"
    )

    create_index(stage, text)

    return job, stage


def test_valid_index(index_environment):

    manager = index_environment

    manager.validate_index(
        manager.data_dir,
        "synthetic-test-model"
    )


def test_invalid_index_rejected(index_environment):

    manager = index_environment

    job, stage = staged_index(
        manager,
        "Invalid synthetic index"
    )

    np.save(
        stage / "embeddings" / "vectors.npy",
        np.array([
            [float("nan"), 1.0]
        ], dtype=np.float32)
    )

    with pytest.raises(ValueError):

        manager.validate_index(
            stage,
            "synthetic-test-model"
        )


def test_publication_invalidates_cache(
    index_environment
):

    manager = index_environment

    question = "Synthetic test question"

    first = retrieval.semantic_search(
        question
    )

    assert first[0]["text"] == (
        "Original synthetic evidence"
    )

    job, stage = staged_index(
        manager,
        "Replacement synthetic evidence"
    )

    manager.validate_index(
        stage,
        "synthetic-test-model"
    )

    manager.publish(
        job,
        stage,
        retrieval.load_index.cache_clear
    )

    assert not manager.journal.exists()

    second = retrieval.semantic_search(
        question
    )

    assert second[0]["text"] == (
        "Replacement synthetic evidence"
    )


def test_failed_publication_rolls_back(
    index_environment
):

    manager = index_environment

    job, stage = staged_index(
        manager,
        "Failed synthetic replacement"
    )

    shutil.rmtree(
        stage / "chunks"
    )

    with pytest.raises(Exception):

        manager.publish(
            job,
            stage,
            retrieval.load_index.cache_clear
        )

    assert not manager.journal.exists()

    result = retrieval.semantic_search(
        "Synthetic test question"
    )

    assert result[0]["text"] == (
        "Original synthetic evidence"
    )


def test_interrupted_transaction_recovery(
    index_environment
):

    manager = index_environment

    job, stage = staged_index(
        manager,
        "Interrupted synthetic replacement"
    )

    previous = (
        manager.workspace
        / job
        / "previous"
    )

    previous.mkdir(
        parents=True
    )

    manager.write_journal(
        job,
        committed=False
    )

    live = manager.data_dir / "raw"

    live.rename(
        previous / "raw"
    )

    (stage / "raw").rename(live)

    assert manager.recover() is True

    assert not manager.journal.exists()

    with pymupdf.open(
        live / "synthetic.pdf"
    ) as document:

        assert "Original synthetic evidence" in (
            document[0].get_text()
        )


def test_cache_clear_preserves_model(
    index_environment
):

    retrieval.semantic_search(
        "Synthetic test question"
    )

    before = retrieval.load_model.cache_info()

    retrieval.load_index.cache_clear()

    retrieval.semantic_search(
        "Synthetic test question"
    )

    after = retrieval.load_model.cache_info()

    assert after.misses == before.misses
