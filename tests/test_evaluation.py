import pytest

from backend.evaluation import store

from backend.evaluation.metrics import (
    retrieval_metrics,
    aggregate_metrics,
    timing_summary,
    citation_metrics,
    grounding_metrics
)


def passage(page, source="synthetic.pdf"):

    return {
        "source": source,
        "page": page,
        "chunk_id": page,
        "similarity": 0.5
    }


def test_perfect_retrieval():

    relevant = [
        passage(1),
        passage(2)
    ]

    result = retrieval_metrics(
        relevant,
        relevant,
        2
    )

    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    assert result["reciprocal_rank"] == 1.0
    assert result["hit"] == 1


def test_partial_retrieval():

    results = [
        passage(9),
        passage(1),
        passage(8)
    ]

    relevant = [
        passage(1),
        passage(2)
    ]

    metrics = retrieval_metrics(
        results,
        relevant,
        3
    )

    assert metrics["precision"] == pytest.approx(1 / 3)
    assert metrics["recall"] == 0.5
    assert metrics["reciprocal_rank"] == 0.5
    assert metrics["hit"] == 1


def test_duplicate_page_not_double_counted():

    results = [
        passage(1),
        passage(1),
        passage(2)
    ]

    relevant = [
        passage(1),
        passage(2)
    ]

    metrics = retrieval_metrics(
        results,
        relevant,
        3
    )

    assert metrics["retrieved_relevant_pages"] == 2

    assert metrics["precision"] == pytest.approx(2 / 3)

    assert metrics["recall"] == 1.0


def test_document_identity_is_preserved():

    metrics = retrieval_metrics(
        [passage(1, "a.pdf")],
        [passage(1, "b.pdf")],
        1
    )

    assert metrics["precision"] == 0
    assert metrics["recall"] == 0
    assert metrics["reciprocal_rank"] == 0
    assert metrics["hit"] == 0


def test_missing_results():

    metrics = retrieval_metrics(
        [],
        [passage(1)],
        5
    )

    assert metrics["precision"] == 0
    assert metrics["recall"] == 0


def test_unlabelled_question_rejected():

    with pytest.raises(ValueError):

        retrieval_metrics(
            [passage(1)],
            [],
            1
        )


def test_requested_k_is_denominator():

    metrics = retrieval_metrics(
        [passage(1)],
        [passage(1)],
        5
    )

    assert metrics["precision"] == 0.2


def test_top_k_prefix():

    metrics = retrieval_metrics(
        [
            passage(9),
            passage(1)
        ],
        [passage(1)],
        1
    )

    assert metrics["hit"] == 0


def test_aggregate_metrics():

    rows = [
        retrieval_metrics(
            [passage(1)],
            [passage(1)],
            1
        ),
        retrieval_metrics(
            [passage(2)],
            [passage(1)],
            1
        )
    ]

    result = aggregate_metrics(rows, 1)

    assert result["questions"] == 2
    assert result["precision_at_k"] == 0.5
    assert result["recall_at_k"] == 0.5
    assert result["mrr_at_k"] == 0.5
    assert result["hit_rate_at_k"] == 0.5


def test_latency_statistics():

    result = timing_summary(
        [10.0, 20.0, 30.0]
    )

    assert result["count"] == 3
    assert result["mean_ms"] == 20.0
    assert result["median_ms"] == 20.0
    assert result["p95_ms"] == pytest.approx(29.0)


def test_empty_latency():

    result = timing_summary([])

    assert result["count"] == 0
    assert result["mean_ms"] is None


def test_citation_validity():

    result = citation_metrics(
        "Claim A [S1]. Claim B [S9].",
        [{"id": "S1"}]
    )

    assert result["citation_occurrences"] == 2
    assert result["citation_validity"] == 0.5
    assert result["invalid_ids"] == ["S9"]


def test_absent_citations_not_perfect():

    result = citation_metrics(
        "No citations in this answer.",
        []
    )

    assert result["citation_validity"] is None


def test_supported_claim():

    result = grounding_metrics(
        "Synthetic statement for testing. [S1]",
        [{
            "id": "S1",
            "text": "Synthetic statement for testing."
        }],
        [{
            "claim": "Synthetic statement for testing.",
            "label": "supported",
            "source_id": "S1",
            "evidence_quote": "Synthetic statement for testing."
        }]
    )

    assert result["reviewer_labelled_support_rate"] == 1.0


def test_invented_evidence_quote_rejected():

    with pytest.raises(ValueError):

        grounding_metrics(
            "Synthetic statement. [S1]",
            [{
                "id": "S1",
                "text": "Original test evidence."
            }],
            [{
                "claim": "Synthetic statement.",
                "label": "supported",
                "source_id": "S1",
                "evidence_quote": "Fabricated supporting quotation."
            }]
        )


def test_uncertain_claim_counted():

    result = grounding_metrics(
        "Synthetic statement.",
        [],
        [{
            "claim": "Synthetic statement.",
            "label": "uncertain",
            "source_id": "",
            "evidence_quote": ""
        }]
    )

    assert result["uncertain"] == 1
    assert result["reviewer_labelled_support_rate"] == 0


def test_duplicate_claim_rejected():

    claim = {
        "claim": "Synthetic statement.",
        "label": "unsupported",
        "source_id": "",
        "evidence_quote": ""
    }

    with pytest.raises(ValueError):

        grounding_metrics(
            "Synthetic statement.",
            [],
            [claim, claim]
        )


def test_evaluation_persistence(
    tmp_path,
    monkeypatch
):

    monkeypatch.setattr(
        store,
        "DB_PATH",
        tmp_path / "isolated_evaluation.db"
    )

    result = store.save_run(
        "retrieval",
        {"software_test": True}
    )

    loaded = store.get_run(result["id"])

    assert loaded["data"]["software_test"] is True

    assert len(store.list_runs()) == 1


def test_annotations_are_version_specific(
    tmp_path,
    monkeypatch
):

    monkeypatch.setattr(
        store,
        "DB_PATH",
        tmp_path / "isolated_annotations.db"
    )

    store.save_annotation(
        "Q001",
        "dataset-v1",
        "index-v1",
        {
            "decision": "draft",
            "review_complete": False
        }
    )

    current = store.get_annotations(
        "dataset-v1",
        "index-v1"
    )

    assert "Q001" in current

    stale_index = store.get_annotations(
        "dataset-v1",
        "index-v2"
    )

    assert stale_index == {}

    stale_dataset = store.get_annotations(
        "dataset-v2",
        "index-v1"
    )

    assert stale_dataset == {}
