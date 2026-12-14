import csv
import json
import re
import sqlite3
import numpy as np

from pathlib import Path
from collections import Counter
from datetime import datetime
from sentence_transformers import SentenceTransformer


ROOT = Path(__file__).resolve().parents[2]

INPUT = ROOT / "research/datasets/candidate_questions.json"

DOCUMENTS = ROOT / "data/processed/documents.json"

INDEX_CONFIG = ROOT / "data/embeddings/index_config.json"

DATABASE = ROOT / "database/evaluation.db"

THRESHOLD = 0.85

TARGETS = {
    "diagnosis": 40,
    "treatment": 40,
    "lifestyle": 30,
    "monitoring": 30,
    "synthetic_case": 30,
    "candidate_out_of_scope": 30
}


def normalize(text):

    return " ".join(
        re.findall(r"\w+", text.casefold())
    )


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def write_csv(path, rows, fields):

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()

        writer.writerows(rows)


def existing_questions():

    results = []

    if not DATABASE.exists():

        print("Existing evaluation database not found.")

        return results

    with sqlite3.connect(
        DATABASE.resolve().as_uri() + "?mode=ro",
        uri=True
    ) as conn:

        tables = conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table'"
        ).fetchall()

        for (table,) in tables:

            safe = '"' + table.replace('"', '""') + '"'

            columns = {
                row[1] for row in conn.execute(
                    f"PRAGMA table_info({safe})"
                )
            }

            if "question" not in columns:
                continue

            values = conn.execute(
                f"SELECT DISTINCT question FROM {safe} "
                "WHERE question IS NOT NULL"
            ).fetchall()

            for (question,) in values:

                if isinstance(question, str):

                    results.append({
                        "table": table,
                        "question": question
                    })

    return results


def main():

    for path in [INPUT, DOCUMENTS]:

        if not path.exists():

            raise FileNotFoundError(path)

    records = read_json(INPUT)

    if not isinstance(records, list) or not records:

        raise ValueError("Candidate dataset is empty or invalid")

    documents = read_json(DOCUMENTS)

    available_pages = {
        (item["source"], item["page"])
        for item in documents
    }

    output = ROOT / "research/results" / (
        "dataset_audit_" +
        datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    )

    output.mkdir(parents=True, exist_ok=False)

    issues = []

    valid_records = []

    seen_ids = set()

    seen_questions = {}


    print("\n===== STRUCTURAL VALIDATION =====")

    for row in records:

        if not isinstance(row, dict):

            issues.append({
                "question_id": "UNKNOWN",
                "issue": "Invalid record structure"
            })

            continue

        qid = row.get("question_id")

        question = row.get("question", "")

        if not isinstance(qid, str) or not qid.strip():

            issues.append({
                "question_id": "UNKNOWN",
                "issue": "Missing question ID"
            })

            continue

        if qid in seen_ids:

            issues.append({
                "question_id": qid,
                "issue": "Duplicate question ID"
            })

        seen_ids.add(qid)

        if not isinstance(question, str) or len(question.strip()) < 20:

            issues.append({
                "question_id": qid,
                "issue": "Missing or short question"
            })

            continue

        key = normalize(question)

        if key in seen_questions:

            issues.append({
                "question_id": qid,
                "issue": (
                    "Exact duplicate of " +
                    seen_questions[key]
                )
            })

        else:

            seen_questions[key] = qid

        if row.get("category") not in TARGETS:

            issues.append({
                "question_id": qid,
                "issue": "Invalid category"
            })

        if row.get("difficulty") not in {
            "easy", "medium", "hard"
        }:

            issues.append({
                "question_id": qid,
                "issue": "Invalid difficulty"
            })

        if row.get("review_status") != "pending":

            issues.append({
                "question_id": qid,
                "issue": "Unexpected review status; inspect manually"
            })

        if row.get("expected_answer") or row.get("relevant_pages"):

            issues.append({
                "question_id": qid,
                "issue": "Existing annotation requires verification"
            })

        context = row.get("generation_context", [])

        if not isinstance(context, list):

            issues.append({
                "question_id": qid,
                "issue": "Invalid generation context"
            })

            context = []

        for page in context:

            if not isinstance(page, dict):

                issues.append({
                    "question_id": qid,
                    "issue": "Invalid source-page reference"
                })

                continue

            reference = (
                page.get("source"),
                page.get("page")
            )

            if reference not in available_pages:

                issues.append({
                    "question_id": qid,
                    "issue": "Generation source-page not found"
                })

        valid_records.append(row)

    if not valid_records:

        raise ValueError("No structurally usable questions")

    print("\n===== SEMANTIC DUPLICATE DETECTION =====")

    model_name = "sentence-transformers/all-MiniLM-L6-v2"

    if INDEX_CONFIG.exists():

        model_name = read_json(INDEX_CONFIG)["model"]

    print("Embedding model:", model_name)

    model = SentenceTransformer(model_name)

    questions = [
        row["question"]
        for row in valid_records
    ]

    vectors = model.encode(
        questions,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True
    )

    matrix = vectors @ vectors.T

    duplicates = []

    for i in range(len(valid_records)):

        for j in range(i + 1, len(valid_records)):

            score = float(matrix[i, j])

            if score >= THRESHOLD:

                duplicates.append({
                    "question_id_a":
                        valid_records[i]["question_id"],
                    "question_id_b":
                        valid_records[j]["question_id"],
                    "question_a": questions[i],
                    "question_b": questions[j],
                    "similarity": round(score, 4),
                    "decision": "pending"
                })

    duplicates.sort(
        key=lambda row: row["similarity"],
        reverse=True
    )

    print("\n===== EXISTING DATASET COMPARISON =====")

    old_records = existing_questions()

    overlaps = []

    if old_records:

        old_vectors = model.encode(
            [row["question"] for row in old_records],
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False
        )

        similarities = vectors @ old_vectors.T

        for i, row in enumerate(valid_records):

            for j, old in enumerate(old_records):

                score = float(similarities[i, j])

                if score >= THRESHOLD:

                    overlaps.append({
                        "question_id": row["question_id"],
                        "candidate_question": row["question"],
                        "existing_question": old["question"],
                        "existing_table": old["table"],
                        "similarity": round(score, 4),
                        "decision": "pending"
                    })

    write_csv(
        output / "structural_issues.csv",
        issues,
        ["question_id", "issue"]
    )

    write_csv(
        output / "semantic_duplicates.csv",
        duplicates,
        [
            "question_id_a", "question_id_b",
            "question_a", "question_b",
            "similarity", "decision"
        ]
    )

    write_csv(
        output / "existing_dataset_overlaps.csv",
        overlaps,
        [
            "question_id",
            "candidate_question",
            "existing_question",
            "existing_table",
            "similarity",
            "decision"
        ]
    )

    review_queue = []

    for row in valid_records:

        review_queue.append({
            "question_id": row["question_id"],
            "question": row["question"],
            "category": row.get("category", ""),
            "difficulty": row.get("difficulty", ""),
            "decision": "pending",
            "review_notes": ""
        })

    write_csv(
        output / "question_review_queue.csv",
        review_queue,
        [
            "question_id",
            "question",
            "category",
            "difficulty",
            "decision",
            "review_notes"
        ]
    )

    distribution = Counter(
        row.get("category", "unknown")
        for row in valid_records
    )

    summary = {
        "total_candidates": len(records),
        "usable_records": len(valid_records),
        "unique_ids": len(seen_ids),
        "unique_normalized_questions": len(seen_questions),
        "category_distribution": dict(distribution),
        "category_targets": TARGETS,
        "structural_issues": len(issues),
        "semantic_duplicate_pairs": len(duplicates),
        "existing_questions_inspected": len(old_records),
        "existing_dataset_overlap_pairs": len(overlaps),
        "semantic_threshold": THRESHOLD,
        "embedding_model": model_name,
        "category_targets_met": all(
            distribution[category] == target
            for category, target in TARGETS.items()
        ),
        "manual_review_required": True
    }

    (output / "validation_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    print("\n===== DATASET QUALITY SUMMARY =====")

    print(json.dumps(summary, indent=2))

    print("\nReports saved:", output)

    print("Original dataset remains unchanged.")

    print("No questions have been approved or deleted.")


if __name__ == "__main__":
    main()

