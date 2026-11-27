import hashlib
import json
import math

from collections import Counter
from statistics import mean

import pandas as pd


METRICS = [
    "precision_at_k",
    "recall_at_k",
    "mrr_at_k",
    "hit_rate_at_k"
]


def stable_hash(value):

    encoded = json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":")
    ).encode("utf-8")

    return hashlib.sha256(encoded).hexdigest()


def comparison_signature(data):

    """Identify benchmarks with comparable evaluation conditions."""

    annotations = data["annotation_snapshot"]

    labels = {}

    for question_id in sorted(data["question_ids"]):

        pages = annotations[question_id]["relevant_pages"]

        labels[question_id] = sorted({
            (page["source"], int(page["page"]))
            for page in pages
        })

    return stable_hash({
        "dataset_hash": data["dataset_hash"],
        "index_hash": data["index_hash"],
        "embedding_model": data["embedding_model"],
        "metric_unit": data["metric_unit"],
        "labels": labels
    })


def load_saved_experiments(client):

    """Read persisted results through the existing FastAPI API."""

    summaries = client.request(
        "GET",
        "/evaluation/runs"
    )

    if not isinstance(summaries, list):

        raise ValueError(
            "Unexpected evaluation runs response"
        )

    records = []

    for item in summaries:

        record = client.request(
            "GET",
            f"/evaluation/runs/{item['id']}"
        )

        records.append(record)

    return records


def partition_experiments(records):

    return {
        "retrieval": [
            item for item in records
            if item["kind"] == "retrieval"
        ],
        "answer_audit": [
            item for item in records
            if item["kind"] == "answer_audit"
        ],
        "grounding_review": [
            item for item in records
            if item["kind"] == "grounding_review"
        ]
    }


def benchmark_catalog(records):

    rows = []

    for record in records:

        data = record["data"]

        rows.append({
            "run_id": record["id"],
            "created_at": record["created_at"],
            "comparison_group": comparison_signature(data),
            "dataset_hash": data["dataset_hash"],
            "index_hash": data["index_hash"],
            "embedding_model": data["embedding_model"],
            "approved_questions": data["approved_questions"],
            "top_k_values": ", ".join(
                str(k) for k in data["top_k_values"]
            ),
            "latency_requested_k": data["latency_requested_k"],
            "repeats": data["repeats"],
            "measured_searches": data["latency"]["count"],
            "mean_latency_ms": data["latency"]["mean_ms"],
            "p95_latency_ms": data["latency"]["p95_ms"],
            "ranking_changes": len(
                data.get("ranking_changes", [])
            )
        })

    frame = pd.DataFrame(rows)

    if not frame.empty:

        frame["created_at"] = pd.to_datetime(
            frame["created_at"],
            utc=True,
            errors="coerce"
        )

        frame = frame.sort_values(
            "created_at",
            ascending=False
        )

    return frame


def quality_frame(records):

    rows = []

    for record in records:

        data = record["data"]

        group = comparison_signature(data)

        for item in data["summary"]:

            precision = float(item["precision_at_k"])
            recall = float(item["recall_at_k"])

            balanced = (
                2 * precision * recall / (precision + recall)
                if precision + recall > 0
                else 0.0
            )

            rows.append({
                "run_id": record["id"],
                "created_at": record["created_at"],
                "comparison_group": group,
                "k": item["k"],
                "questions": item["questions"],
                **{
                    name: item[name]
                    for name in METRICS
                },
                "balanced_score": balanced
            })

    frame = pd.DataFrame(rows)

    if not frame.empty:

        frame["created_at"] = pd.to_datetime(
            frame["created_at"],
            utc=True,
            errors="coerce"
        )

    return frame


def optimize_top_k(
    frame,
    objective="balanced_score",
    minimum_recall=0.0
):

    allowed = METRICS + ["balanced_score"]

    if objective not in allowed:
        raise ValueError("Unsupported optimization objective")

    if not 0 <= minimum_recall <= 1:
        raise ValueError("Minimum recall must be between 0 and 1")

    if frame.empty:
        return None

    if frame["run_id"].nunique() != 1:

        raise ValueError(
            "Top-k optimization requires one selected benchmark"
        )

    eligible = frame[
        frame["recall_at_k"] >= minimum_recall
    ].copy()

    if eligible.empty:
        return None

    eligible = eligible.sort_values(
        [objective, "k"],
        ascending=[False, True]
    )

    return eligible.iloc[0].to_dict()


def category_metrics(record):

    details = pd.DataFrame(
        record["data"]["details"]
    )

    if details.empty:

        return pd.DataFrame()

    if details.duplicated(
        ["question_id", "k"]
    ).any():

        raise ValueError(
            "Duplicate question/top-k metric rows"
        )

    result = (
        details.groupby(
            ["category", "k"],
            as_index=False
        )
        .agg(
            questions=("question_id", "nunique"),
            precision_at_k=("precision", "mean"),
            recall_at_k=("recall", "mean"),
            mrr_at_k=("reciprocal_rank", "mean"),
            hit_rate_at_k=("hit", "mean")
        )
    )

    return result


def latency_quality_frame(records):

    """Join quality only to the k that was actually timed."""

    rows = []

    for record in records:

        data = record["data"]

        measured_k = data["latency_requested_k"]

        quality = next(
            (
                item for item in data["summary"]
                if item["k"] == measured_k
            ),
            None
        )

        if quality is None:
            continue

        latency = data["latency"]

        if latency["mean_ms"] is None:
            continue

        rows.append({
            "run_id": record["id"],
            "created_at": record["created_at"],
            "comparison_group": comparison_signature(data),
            "measured_k": measured_k,
            "questions": quality["questions"],
            "repeats": data["repeats"],
            "mean_latency_ms": latency["mean_ms"],
            "median_latency_ms": latency["median_ms"],
            "p95_latency_ms": latency["p95_ms"],
            "measured_searches": latency["count"],
            **{
                key: quality[key]
                for key in METRICS
            }
        })

    frame = pd.DataFrame(rows)

    if not frame.empty:

        frame["created_at"] = pd.to_datetime(
            frame["created_at"],
            utc=True,
            errors="coerce"
        )

    return frame


def timing_frame(record):

    rows = record["data"].get(
        "timing_records",
        []
    )

    frame = pd.DataFrame(rows)

    if not frame.empty:

        frame["latency_ms"] = pd.to_numeric(
            frame["latency_ms"],
            errors="coerce"
        )

        frame = frame[
            frame["latency_ms"].map(
                lambda value: (
                    pd.notna(value)
                    and math.isfinite(value)
                    and value >= 0
                )
            )
        ]

    return frame


def citation_frame(records):

    rows = []

    for record in records:

        data = record["data"]

        result = data["result"]
        citation = data["citation"]

        total = citation["citation_occurrences"]
        valid = citation["valid_occurrences"]

        rows.append({
            "audit_id": record["id"],
            "created_at": record["created_at"],
            "dataset_hash": data["dataset_hash"],
            "index_hash": data["index_hash"],
            "question_id": data["question_id"],
            "model": result.get("model"),
            "status": result.get("status"),
            "top_k": data["top_k"],
            "citation_occurrences": total,
            "valid_occurrences": valid,
            "invalid_occurrences": total - valid,
            "citation_validity": citation["citation_validity"],
            "invalid_ids": ", ".join(
                citation["invalid_ids"]
            ),
            "latency_ms": data["measured_latency_ms"]
        })

    frame = pd.DataFrame(rows)

    if not frame.empty:

        frame["created_at"] = pd.to_datetime(
            frame["created_at"],
            utc=True,
            errors="coerce"
        )

    return frame


def latest_grounding_reviews(records):

    """Use only the latest saved review of each audited answer."""

    latest = {}

    for record in records:

        audit_id = record["data"]["audit_id"]

        previous = latest.get(audit_id)

        if (
            previous is None
            or record["created_at"] > previous["created_at"]
        ):

            latest[audit_id] = record

    return sorted(
        latest.values(),
        key=lambda item: item["created_at"]
    )


def grounding_frame(records):

    rows = []

    for record in latest_grounding_reviews(records):

        data = record["data"]
        metrics = data["metrics"]

        rows.append({
            "review_id": record["id"],
            "audit_id": data["audit_id"],
            "created_at": record["created_at"],
            "dataset_hash": data["dataset_hash"],
            "index_hash": data["index_hash"],
            "reviewed_claims": metrics["reviewed_claims"],
            "supported": metrics["supported"],
            "unsupported": metrics["unsupported"],
            "uncertain": metrics["uncertain"],
            "support_rate": metrics[
                "reviewer_labelled_support_rate"
            ]
        })

    frame = pd.DataFrame(rows)

    if not frame.empty:

        frame["created_at"] = pd.to_datetime(
            frame["created_at"],
            utc=True,
            errors="coerce"
        )

    return frame


def grounding_summary(frame):

    if frame.empty:

        return {
            "reviewed_answers": 0,
            "reviewed_claims": 0,
            "supported": 0,
            "unsupported": 0,
            "uncertain": 0,
            "support_rate": None
        }

    total = int(frame["reviewed_claims"].sum())
    supported = int(frame["supported"].sum())

    return {
        "reviewed_answers": len(frame),
        "reviewed_claims": total,
        "supported": supported,
        "unsupported": int(
            frame["unsupported"].sum()
        ),
        "uncertain": int(
            frame["uncertain"].sum()
        ),
        "support_rate": (
            supported / total
            if total else None
        )
    }


def evidence_coverage(record, k):

    """Compare retrieved pages with the run's saved relevance labels."""

    data = record["data"]

    annotations = data["annotation_snapshot"]

    relevant_by_document = Counter()
    retrieved_by_document = Counter()
    matched_by_document = Counter()

    relevant_units = set()
    retrieved_units = set()

    for question_id in data["question_ids"]:

        for page in annotations[question_id]["relevant_pages"]:

            relevant_units.add((
                question_id,
                page["source"],
                int(page["page"])
            ))

    for detail in data["details"]:

        if detail["k"] != k:
            continue

        for item in detail["ranked_results"]:

            retrieved_units.add((
                detail["question_id"],
                item["source"],
                int(item["page"])
            ))

    matched_units = relevant_units & retrieved_units

    for question_id, source, page in relevant_units:
        relevant_by_document[source] += 1

    for question_id, source, page in retrieved_units:
        retrieved_by_document[source] += 1

    for question_id, source, page in matched_units:
        matched_by_document[source] += 1

    documents = sorted(
        set(relevant_by_document)
        | set(retrieved_by_document)
    )

    rows = []

    for source in documents:

        relevant = relevant_by_document[source]
        retrieved = retrieved_by_document[source]
        matched = matched_by_document[source]

        rows.append({
            "document": source,
            "labelled_page_instances": relevant,
            "retrieved_page_instances": retrieved,
            "matched_page_instances": matched,
            "missed_page_instances": relevant - matched,
            "labelled_page_recall": (
                matched / relevant
                if relevant else None
            )
        })

    missing = [
        {
            "question_id": question_id,
            "source": source,
            "page": page
        }
        for question_id, source, page in sorted(
            relevant_units - retrieved_units
        )
    ]

    coverage = {
        "relevant_instances": len(relevant_units),
        "retrieved_instances": len(retrieved_units),
        "matched_instances": len(matched_units),
        "coverage_rate": (
            len(matched_units) / len(relevant_units)
            if relevant_units else None
        )
    }

    return pd.DataFrame(rows), pd.DataFrame(missing), coverage
