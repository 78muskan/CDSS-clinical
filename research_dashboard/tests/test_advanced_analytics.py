from copy import deepcopy

import pandas as pd
import pytest

from utils.research_analytics import (
    comparison_signature,
    benchmark_catalog,
    quality_frame,
    optimize_top_k,
    category_metrics,
    latency_quality_frame,
    timing_frame,
    citation_frame,
    latest_grounding_reviews,
    grounding_frame,
    grounding_summary,
    evidence_coverage,
    partition_experiments,
    load_saved_experiments
)


def retrieval_fixture():

    """Isolated mathematical software test fixture."""

    return {
        "id": "test-run-1",
        "kind": "retrieval",
        "created_at": "2026-01-01T00:00:00+00:00",
        "data": {
            "dataset_hash": "synthetic-dataset",
            "index_hash": "synthetic-index",
            "embedding_model": "software-test-model",
            "metric_unit": "Unique relevant document-pages",
            "approved_questions": 1,
            "question_ids": ["Q001"],
            "annotation_snapshot": {
                "Q001": {
                    "relevant_pages": [
                        {
                            "source": "a.pdf",
                            "page": 1
                        },
                        {
                            "source": "b.pdf",
                            "page": 2
                        }
                    ],
                    "notes": "Synthetic test labels",
                    "decision": "answerable",
                    "review_complete": True
                }
            },
            "top_k_values": [1, 3],
            "repeats": 2,
            "latency_requested_k": 3,
            "ranking_changes": [],
            "latency": {
                "count": 2,
                "mean_ms": 15.0,
                "median_ms": 15.0,
                "p95_ms": 19.5
            },
            "timing_records": [
                {
                    "question_id": "Q001",
                    "repeat": 1,
                    "requested_k": 3,
                    "latency_ms": 10.0
                },
                {
                    "question_id": "Q001",
                    "repeat": 2,
                    "requested_k": 3,
                    "latency_ms": 20.0
                }
            ],
            "summary": [
                {
                    "k": 1,
                    "questions": 1,
                    "precision_at_k": 1.0,
                    "recall_at_k": 0.5,
                    "mrr_at_k": 1.0,
                    "hit_rate_at_k": 1.0
                },
                {
                    "k": 3,
                    "questions": 1,
                    "precision_at_k": 1 / 3,
                    "recall_at_k": 0.5,
                    "mrr_at_k": 1.0,
                    "hit_rate_at_k": 1.0
                }
            ],
            "details": [
                {
                    "question_id": "Q001",
                    "category": "Synthetic test category",
                    "k": 1,
                    "precision": 1.0,
                    "recall": 0.5,
                    "reciprocal_rank": 1.0,
                    "hit": 1,
                    "ranked_results": [
                        {
                            "source": "a.pdf",
                            "page": 1
                        }
                    ]
                },
                {
                    "question_id": "Q001",
                    "category": "Synthetic test category",
                    "k": 3,
                    "precision": 1 / 3,
                    "recall": 0.5,
                    "reciprocal_rank": 1.0,
                    "hit": 1,
                    "ranked_results": [
                        {
                            "source": "a.pdf",
                            "page": 1
                        },
                        {
                            "source": "a.pdf",
                            "page": 1
                        },
                        {
                            "source": "c.pdf",
                            "page": 9
                        }
                    ]
                }
            ]
        }
    }


def grounding_fixture(
    review_id,
    created_at,
    supported,
    audit_id="audit-1"
):

    total = 4

    return {
        "id": review_id,
        "kind": "grounding_review",
        "created_at": created_at,
        "data": {
            "audit_id": audit_id,
            "dataset_hash": "synthetic-dataset",
            "index_hash": "synthetic-index",
            "metrics": {
                "reviewed_claims": total,
                "supported": supported,
                "unsupported": total - supported,
                "uncertain": 0,
                "reviewer_labelled_support_rate": (
                    supported / total
                )
            }
        }
    }


def test_identical_experiments_comparable():

    first = retrieval_fixture()
    second = deepcopy(first)

    second["id"] = "test-run-2"

    assert comparison_signature(
        first["data"]
    ) == comparison_signature(
        second["data"]
    )


def test_changed_labels_not_comparable():

    first = retrieval_fixture()
    second = deepcopy(first)

    second["data"]["annotation_snapshot"][
        "Q001"
    ]["relevant_pages"].append({
        "source": "new.pdf",
        "page": 4
    })

    assert comparison_signature(
        first["data"]
    ) != comparison_signature(
        second["data"]
    )


def test_changed_index_not_comparable():

    first = retrieval_fixture()
    second = deepcopy(first)

    second["data"]["index_hash"] = "new-index"

    assert comparison_signature(
        first["data"]
    ) != comparison_signature(
        second["data"]
    )


def test_annotation_note_not_relevance_change():

    first = retrieval_fixture()
    second = deepcopy(first)

    second["data"]["annotation_snapshot"][
        "Q001"
    ]["notes"] = "Edited explanatory note"

    assert comparison_signature(
        first["data"]
    ) == comparison_signature(
        second["data"]
    )


def test_benchmark_catalog():

    frame = benchmark_catalog([
        retrieval_fixture()
    ])

    assert len(frame) == 1

    assert frame.iloc[0]["measured_searches"] == 2


def test_balanced_score():

    frame = quality_frame([
        retrieval_fixture()
    ])

    result = frame[
        frame["k"] == 1
    ].iloc[0]

    assert result["balanced_score"] == pytest.approx(
        2 / 3
    )


def test_optimize_top_k():

    frame = quality_frame([
        retrieval_fixture()
    ])

    best = optimize_top_k(
        frame,
        objective="balanced_score"
    )

    assert best["k"] == 1


def test_recall_constraint():

    frame = quality_frame([
        retrieval_fixture()
    ])

    best = optimize_top_k(
        frame,
        minimum_recall=0.9
    )

    assert best is None


def test_smaller_k_wins_tie():

    frame = quality_frame([
        retrieval_fixture()
    ])

    best = optimize_top_k(
        frame,
        objective="recall_at_k"
    )

    assert best["k"] == 1


def test_optimization_rejects_mixed_runs():

    first = retrieval_fixture()
    second = deepcopy(first)

    second["id"] = "test-run-2"

    frame = quality_frame([
        first,
        second
    ])

    with pytest.raises(ValueError):

        optimize_top_k(frame)


def test_category_aggregation():

    result = category_metrics(
        retrieval_fixture()
    )

    row = result[
        result["k"] == 1
    ].iloc[0]

    assert row["questions"] == 1

    assert row["recall_at_k"] == 0.5


def test_latency_only_matches_measured_k():

    frame = latency_quality_frame([
        retrieval_fixture()
    ])

    assert len(frame) == 1

    assert frame.iloc[0]["measured_k"] == 3

    assert frame.iloc[0]["mean_latency_ms"] == 15.0

    assert frame.iloc[0]["precision_at_k"] == pytest.approx(
        1 / 3
    )


def test_invalid_timings_excluded():

    record = retrieval_fixture()

    record["data"]["timing_records"].append({
        "question_id": "Q001",
        "repeat": 3,
        "requested_k": 3,
        "latency_ms": -1.0
    })

    frame = timing_frame(record)

    assert len(frame) == 2


def test_citation_counts():

    record = {
        "id": "audit-1",
        "kind": "answer_audit",
        "created_at": "2026-01-01T00:00:00+00:00",
        "data": {
            "dataset_hash": "dataset",
            "index_hash": "index",
            "question_id": "Q001",
            "top_k": 3,
            "measured_latency_ms": 50.0,
            "result": {
                "model": "test-model",
                "status": "generated"
            },
            "citation": {
                "citation_occurrences": 3,
                "valid_occurrences": 2,
                "invalid_ids": ["S9"],
                "citation_validity": 2 / 3
            }
        }
    }

    frame = citation_frame([record])

    assert frame.iloc[0]["invalid_occurrences"] == 1


def test_latest_grounding_review_only():

    older = grounding_fixture(
        "review-old",
        "2026-01-01T00:00:00+00:00",
        1
    )

    newer = grounding_fixture(
        "review-new",
        "2026-01-02T00:00:00+00:00",
        3
    )

    records = latest_grounding_reviews([
        older,
        newer
    ])

    assert len(records) == 1

    assert records[0]["id"] == "review-new"


def test_grounding_summary():

    first = grounding_fixture(
        "review-1",
        "2026-01-01T00:00:00+00:00",
        3,
        "audit-1"
    )

    second = grounding_fixture(
        "review-2",
        "2026-01-02T00:00:00+00:00",
        1,
        "audit-2"
    )

    frame = grounding_frame([
        first,
        second
    ])

    summary = grounding_summary(frame)

    assert summary["reviewed_answers"] == 2

    assert summary["reviewed_claims"] == 8

    assert summary["support_rate"] == 0.5


def test_empty_grounding_not_zero_accuracy():

    result = grounding_summary(
        pd.DataFrame()
    )

    assert result["support_rate"] is None


def test_evidence_coverage_deduplicates_pages():

    frame, missing, coverage = evidence_coverage(
        retrieval_fixture(),
        3
    )

    assert coverage["relevant_instances"] == 2
    assert coverage["retrieved_instances"] == 2
    assert coverage["matched_instances"] == 1

    assert coverage["coverage_rate"] == 0.5

    assert len(missing) == 1

    assert missing.iloc[0]["source"] == "b.pdf"


def test_unlabelled_document_not_zero_recall():

    frame, _, _ = evidence_coverage(
        retrieval_fixture(),
        3
    )

    result = frame[
        frame["document"] == "c.pdf"
    ].iloc[0]

    assert pd.isna(
        result["labelled_page_recall"]
    )


def test_empty_experiment_partition():

    result = partition_experiments([])

    assert result["retrieval"] == []
    assert result["answer_audit"] == []
    assert result["grounding_review"] == []


def test_load_saved_records():

    record = retrieval_fixture()

    class IsolatedTestClient:

        def request(self, method, endpoint):

            assert method == "GET"

            if endpoint == "/evaluation/runs":

                return [{
                    "id": record["id"],
                    "kind": record["kind"]
                }]

            assert endpoint == (
                "/evaluation/runs/" + record["id"]
            )

            return record

    records = load_saved_experiments(
        IsolatedTestClient()
    )

    assert len(records) == 1

    assert records[0]["id"] == record["id"]
