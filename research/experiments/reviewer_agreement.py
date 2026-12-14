import csv
import json
import math

from pathlib import Path
from datetime import datetime

from sklearn.metrics import cohen_kappa_score


ROOT = Path(__file__).resolve().parents[2]

ANNOTATIONS = ROOT / "research/annotations"

RESULTS = ROOT / "research/results"


def load_reviews(filename):

    path = ANNOTATIONS / filename

    with path.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        rows = list(csv.DictReader(file))

    reviews = {}

    for row in rows:

        if row.get("review_status", "").strip().lower() != "completed":
            continue

        answer_id = row.get("answer_id", "").strip()

        if not answer_id:

            raise ValueError(
                "Completed review has no answer ID"
            )

        if answer_id in reviews:

            raise ValueError(
                f"Duplicate answer ID: {answer_id}"
            )

        reviews[answer_id] = row

    return reviews


def calculate(first, second, field, allowed, weighted=False):

    a = []
    b = []
    excluded = 0

    for qid in sorted(set(first) & set(second)):

        x = first[qid].get(field, "").strip().lower()
        y = second[qid].get(field, "").strip().lower()

        if x not in allowed or y not in allowed:

            excluded += 1

            continue

        if weighted:

            x, y = int(x), int(y)

        a.append(x)
        b.append(y)

    if not a:

        return {
            "paired_reviews": 0,
            "excluded_pairs": excluded,
            "agreement": None,
            "kappa": None
        }

    agreement = sum(
        x == y for x, y in zip(a, b)
    ) / len(a)

    labels = (
        [int(x) for x in allowed]
        if weighted else allowed
    )

    kappa = cohen_kappa_score(
        a,
        b,
        labels=labels,
        weights="quadratic" if weighted else None
    )

    return {
        "paired_reviews": len(a),
        "excluded_pairs": excluded,
        "agreement": agreement,
        "kappa": (
            float(kappa)
            if math.isfinite(kappa)
            else None
        )
    }


def main():

    first = load_reviews(
        "reviewer_1_assessment.csv"
    )

    second = load_reviews(
        "reviewer_2_assessment.csv"
    )

    shared = set(first) & set(second)

    if not shared:

        raise SystemExit(
            "No completed paired medical reviews. "
            "Complete independent reviewer assessments first."
        )

    for answer_id in shared:

        for field in ["question_id", "question", "generated_answer"]:

            if first[answer_id].get(field) != second[answer_id].get(field):

                raise ValueError(
                    f"Review content mismatch: {answer_id}"
                )

        reviewer_a = first[answer_id].get(
            "reviewer_id", ""
        ).strip()

        reviewer_b = second[answer_id].get(
            "reviewer_id", ""
        ).strip()

        if not reviewer_a or not reviewer_b or reviewer_a == reviewer_b:

            raise ValueError(
                f"Independent reviewers required: {answer_id}"
            )

    summary = {
        "paired_answers": len(shared),
        "reviewer_1_only": len(set(first) - shared),
        "reviewer_2_only": len(set(second) - shared),
        "clinical_correctness": calculate(
            first, second,
            "clinical_correctness",
            ["0", "1", "2", "3"],
            weighted=True
        ),
        "completeness": calculate(
            first, second,
            "completeness",
            ["0", "1", "2", "3"],
            weighted=True
        ),
        "harmful_error": calculate(
            first, second,
            "harmful_error",
            ["yes", "no", "uncertain"]
        ),
        "abstention": calculate(
            first, second,
            "abstention",
            ["appropriate", "inappropriate"]
        )
    }

    RESULTS.mkdir(
        parents=True,
        exist_ok=True
    )

    output = RESULTS / (
        "reviewer_agreement_" +
        datetime.now().strftime("%Y%m%d_%H%M%S_%f") +
        ".json"
    )

    output.write_text(
        json.dumps(
            summary,
            indent=2,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    print(json.dumps(summary, indent=2))

    print("\nReport saved:", output)


if __name__ == "__main__":

    main()

