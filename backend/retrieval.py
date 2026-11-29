# PHASE_12_RETRIEVAL

import os
import json
import time
import hashlib

from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path
from threading import RLock

import numpy as np

from sentence_transformers import SentenceTransformer


BASE_DIR = Path(__file__).resolve().parent.parent

INDEX_DIR = BASE_DIR / "data" / "embeddings"

INDEX_FILES = (
    "index_config.json",
    "vectors.npy",
    "metadata.json"
)

LOCK = RLock()

CACHE_ENABLED = (
    os.getenv("CDSS_RETRIEVAL_CACHE", "1") == "1"
)

CACHE_BYPASS = ContextVar(
    "cdss_cache_bypass",
    default=False
)

CURRENT_SIGNATURE = None
CURRENT_INDEX_HASH = None

COUNTERS = {
    "retrieval_calls": 0,
    "cached_calls": 0,
    "uncached_calls": 0,
    "index_invalidations": 0
}


@contextmanager
def bypass_retrieval_cache():

    token = CACHE_BYPASS.set(True)

    try:

        yield

    finally:

        CACHE_BYPASS.reset(token)


def index_signature():

    values = []

    for name in INDEX_FILES:

        path = INDEX_DIR / name

        stat = path.stat()

        values.append((
            name,
            stat.st_size,
            stat.st_mtime_ns,
            stat.st_ctime_ns,
            stat.st_ino
        ))

    return (
        str(INDEX_DIR.resolve()),
        tuple(values)
    )


def fingerprint_index():

    digest = hashlib.sha256()

    for name in INDEX_FILES:

        digest.update(name.encode("utf-8"))

        digest.update(b"\0")

        with (INDEX_DIR / name).open("rb") as file:

            for block in iter(
                lambda: file.read(1024 * 1024),
                b""
            ):

                digest.update(block)

    return digest.hexdigest()


@lru_cache(maxsize=1)
def load_model(model_name):

    return SentenceTransformer(
        model_name
    )


@lru_cache(maxsize=1)
def _load_index(signature):

    config = json.loads(
        (
            INDEX_DIR
            / "index_config.json"
        ).read_text(
            encoding="utf-8-sig"
        )
    )

    model_name = config["model"]

    model = load_model(model_name)

    vectors = np.load(
        INDEX_DIR / "vectors.npy",
        allow_pickle=False
    )

    metadata = json.loads(
        (
            INDEX_DIR / "metadata.json"
        ).read_text(
            encoding="utf-8-sig"
        )
    )

    if (
        vectors.ndim != 2
        or len(vectors) != len(metadata)
        or not len(metadata)
    ):

        raise ValueError(
            "Vector and metadata mismatch"
        )

    if not np.isfinite(vectors).all():

        raise ValueError(
            "Index contains non-finite vectors"
        )

    # Protect the shared cached matrix against
    # accidental in-place modification.
    vectors.setflags(write=False)

    return model, vectors, metadata


def _clear_index_caches():

    global CURRENT_SIGNATURE
    global CURRENT_INDEX_HASH

    _cached_ranking.cache_clear()

    _cached_embedding.cache_clear()

    _load_index.cache_clear()

    CURRENT_SIGNATURE = None

    CURRENT_INDEX_HASH = None


def clear_index_cache():

    with LOCK:

        _clear_index_caches()

        COUNTERS["index_invalidations"] += 1


def _current_index():

    global CURRENT_SIGNATURE
    global CURRENT_INDEX_HASH

    signature = index_signature()

    if CURRENT_SIGNATURE != signature:

        if CURRENT_SIGNATURE is not None:

            COUNTERS["index_invalidations"] += 1

        _clear_index_caches()

        model, vectors, metadata = _load_index(
            signature
        )

        fingerprint = fingerprint_index()

        if index_signature() != signature:

            _clear_index_caches()

            raise RuntimeError(
                "Index changed while being loaded"
            )

        CURRENT_SIGNATURE = signature

        CURRENT_INDEX_HASH = fingerprint

    else:

        model, vectors, metadata = _load_index(
            signature
        )

    return (
        model,
        vectors,
        metadata
    )


def load_index():

    with LOCK:

        return _current_index()


# Preserve the existing IndexManager API.
load_index.cache_clear = clear_index_cache

load_index.cache_info = _load_index.cache_info


def _encode(question, model):

    vector = model.encode(
        [question],
        normalize_embeddings=True,
        convert_to_numpy=True
    )[0]

    vector.setflags(write=False)

    return vector


@lru_cache(maxsize=128)
def _cached_embedding(index_hash, question):

    model, _, _ = _current_index()

    return _encode(question, model)


def _calculate_ranking(
    vectors,
    query_vector
):

    scores = vectors @ query_vector

    # Preserve the existing ranking algorithm,
    # including existing tie-order behavior.
    indices = np.argsort(scores)[::-1][:10]

    return tuple(
        (
            int(index),
            round(float(scores[index]), 4)
        )
        for index in indices
    )


@lru_cache(maxsize=128)
def _cached_ranking(index_hash, question):

    _, vectors, _ = _current_index()

    query_vector = _cached_embedding(
        index_hash,
        question
    )

    return _calculate_ranking(
        vectors,
        query_vector
    )


def semantic_search(question, top_k=5):

    if not isinstance(question, str):

        raise TypeError(
            "Question must be a string"
        )

    if not question.strip():

        raise ValueError(
            "Question cannot be empty"
        )

    if (
        not isinstance(top_k, int)
        or isinstance(top_k, bool)
        or not 1 <= top_k <= 10
    ):

        raise ValueError(
            "top_k must be between 1 and 10"
        )

    with LOCK:

        model, vectors, metadata = (
            _current_index()
        )

        COUNTERS["retrieval_calls"] += 1

        use_cache = (
            CACHE_ENABLED
            and not CACHE_BYPASS.get()
        )

        if use_cache:

            COUNTERS["cached_calls"] += 1

            ranking = _cached_ranking(
                CURRENT_INDEX_HASH,
                question
            )

        else:

            COUNTERS["uncached_calls"] += 1

            query_vector = _encode(
                question,
                model
            )

            ranking = _calculate_ranking(
                vectors,
                query_vector
            )

        # Return fresh dictionaries to prevent
        # callers from altering cached rankings.
        return [
            {
                **metadata[index],
                "similarity": similarity
            }
            for index, similarity
            in ranking[:top_k]
        ]


def clear_query_caches():

    with LOCK:

        _cached_ranking.cache_clear()

        _cached_embedding.cache_clear()


def cache_status():

    with LOCK:

        ranking = (
            _cached_ranking.cache_info()
        )

        embedding = (
            _cached_embedding.cache_info()
        )

        total = ranking.hits + ranking.misses

        return {
            **COUNTERS,
            "enabled": CACHE_ENABLED,
            "index_hash": CURRENT_INDEX_HASH,

            "model_cache":
                load_model.cache_info()._asdict(),

            "index_cache":
                _load_index.cache_info()._asdict(),

            "embedding_cache":
                embedding._asdict(),

            "retrieval_cache":
                ranking._asdict(),

            "cache_hit_rate": (
                ranking.hits / total
                if total
                else None
            )
        }


if __name__ == "__main__":

    question = input(
        "Clinical question: "
    )

    started = time.perf_counter()

    for result in semantic_search(question):

        print("\nSource:", result["source"])

        print("Page:", result["page"])

        print("Similarity:", result["similarity"])

        print(result["text"])

    print(
        "\nElapsed milliseconds:",
        round(
            (time.perf_counter() - started)
            * 1000,
            3
        )
    )
