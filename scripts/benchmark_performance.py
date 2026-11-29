import json
import math
import time
import statistics
import platform

from pathlib import Path
from datetime import datetime, timezone

from backend import retrieval


ROOT = Path(__file__).resolve().parent.parent

DATASET = ROOT / "evaluation" / "questions.json"

OUTPUT = ROOT / "evaluation" / "performance_results.json"

TOP_K = 5

REPEATS = 5


def summarize(values):

    ordered = sorted(values)

    p95_index = max(
        0,
        math.ceil(len(ordered) * 0.95) - 1
    )

    return {
        "count": len(values),
        "mean_ms": statistics.mean(values),
        "median_ms": statistics.median(values),
        "p95_ms": ordered[p95_index],
        "minimum_ms": min(values),
        "maximum_ms": max(values)
    }


def timed_search(question):

    started = time.perf_counter()

    results = retrieval.semantic_search(
        question,
        top_k=TOP_K
    )

    elapsed = (
        time.perf_counter() - started
    ) * 1000

    return elapsed, results


def main():

    questions = json.loads(
        DATASET.read_text(
            encoding="utf-8-sig"
        )
    )

    if not questions:

        raise RuntimeError(
            "Evaluation questions are missing"
        )

    if not retrieval.CACHE_ENABLED:

        raise RuntimeError(
            "Enable retrieval caching for comparison"
        )

    starting_signature = retrieval.index_signature()

    print("Loading model and index...")

    started = time.perf_counter()

    retrieval.load_index()

    model_index_access_ms = (
        time.perf_counter() - started
    ) * 1000

    with retrieval.bypass_retrieval_cache():

        retrieval.semantic_search(
            questions[0]["question"],
            top_k=TOP_K
        )

    initial_hash = retrieval.cache_status()[
        "index_hash"
    ]

    rows = []

    uncached_samples = []
    cold_cache_samples = []
    warm_cache_samples = []

    for item in questions:

        question = item["question"]

        retrieval.clear_query_caches()

        cold_ms, reference = timed_search(
            question
        )

        cold_cache_samples.append(cold_ms)

        for repeat in range(REPEATS):

            # Alternate measurement order
            # to reduce systematic order bias.

            if repeat % 2 == 0:

                with retrieval.bypass_retrieval_cache():

                    uncached_ms, uncached = (
                        timed_search(question)
                    )

                warm_ms, cached = timed_search(
                    question
                )

            else:

                warm_ms, cached = timed_search(
                    question
                )

                with retrieval.bypass_retrieval_cache():

                    uncached_ms, uncached = (
                        timed_search(question)
                    )

            if cached != uncached or cached != reference:

                raise RuntimeError(
                    "Ranking or similarity mismatch: "
                    + item["id"]
                )

            uncached_samples.append(
                uncached_ms
            )

            warm_cache_samples.append(
                warm_ms
            )

            rows.append({
                "question_id": item["id"],
                "repeat": repeat + 1,
                "uncached_ms": uncached_ms,
                "warm_cached_ms": warm_ms,
                "results_equal": True
            })

        print(
            "Verified:",
            item["id"],
            "| cold cache:",
            round(cold_ms, 3),
            "ms"
        )

    if (
        retrieval.index_signature()
        != starting_signature
    ):

        raise RuntimeError(
            "Index changed during performance testing"
        )

    uncached = summarize(
        uncached_samples
    )

    warm = summarize(
        warm_cache_samples
    )

    cold = summarize(
        cold_cache_samples
    )

    speedup = (
        uncached["mean_ms"] / warm["mean_ms"]
        if warm["mean_ms"] > 0
        else None
    )

    reduction = (
        (
            uncached["mean_ms"] - warm["mean_ms"]
        )
        / uncached["mean_ms"] * 100
        if uncached["mean_ms"] > 0
        else None
    )

    result = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "platform": platform.platform(),

        "python_version": platform.python_version(),

        "questions": len(questions),

        "repeats_per_question": REPEATS,

        "top_k": TOP_K,

        "index_fingerprint": initial_hash,

        "model_index_access_ms":
            model_index_access_ms,

        "uncached": uncached,

        "cold_cache": cold,

        "warm_cache": warm,

        "mean_speedup_factor": speedup,

        "mean_latency_reduction_percent":
            reduction,

        "all_rankings_equal": True,

        "measurements": rows,

        "limitation": (
            "Repeated-query retrieval microbenchmark; "
            "excludes LLM generation, HTTP transport "
            "and authentication."
        )
    }

    OUTPUT.write_text(
        json.dumps(
            result,
            indent=2,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    print("\n===== ACTUAL PERFORMANCE RESULTS =====")

    print(
        "Uncached mean:",
        round(uncached["mean_ms"], 4),
        "ms"
    )

    print(
        "Cold-cache mean:",
        round(cold["mean_ms"], 4),
        "ms"
    )

    print(
        "Warm-cache mean:",
        round(warm["mean_ms"], 4),
        "ms"
    )

    print(
        "Mean speedup:",
        round(speedup, 3)
        if speedup is not None
        else "Unavailable"
    )

    print(
        "Mean latency reduction (%):",
        round(reduction, 3)
        if reduction is not None
        else "Unavailable"
    )

    print(
        "Retrieval results identical: True"
    )

    print("Saved:", OUTPUT)


if __name__ == "__main__":

    main()
