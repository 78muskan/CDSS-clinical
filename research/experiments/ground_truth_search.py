import argparse
import json
import re

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DOCUMENTS = ROOT / "data/processed/documents.json"


def search_documents(keywords, limit):

    documents = json.loads(
        DOCUMENTS.read_text(encoding="utf-8-sig")
    )

    terms = [
        word.strip().casefold()
        for word in keywords.split(",")
        if word.strip()
    ]

    if not terms:

        raise ValueError("Enter at least one keyword")

    results = []

    for document in documents:

        text = document["text"]

        normalized = re.sub(
            r"\s+", " ", text
        ).casefold()

        matched = [
            term for term in terms
            if term in normalized
        ]

        if not matched:

            continue

        score = len(matched)

        results.append({
            "source": document["source"],
            "page": document["page"],
            "matched_keywords": matched,
            "score": score,
            "text": text
        })

    results.sort(
        key=lambda row: row["score"],
        reverse=True
    )

    return results[:limit]


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--keywords",
        required=True
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=15
    )

    args = parser.parse_args()

    if args.limit < 1:

        raise ValueError("Limit must be positive")

    results = search_documents(
        args.keywords,
        args.limit
    )

    print("\n===== KEYWORD EVIDENCE SEARCH =====")

    print("Keywords:", args.keywords)

    print("Displayed matches:", len(results))

    for index, item in enumerate(results, 1):

        print("\n" + "=" * 65)

        print("Result:", index)

        print("Document:", item["source"])

        print("PDF page:", item["page"])

        print(
            "Matched keywords:",
            ", ".join(item["matched_keywords"])
        )

        print("\nPage content:\n")

        print(item["text"])

    print("\n===== SEARCH COMPLETE =====")

    print(
        "These matches require independent review."
    )


if __name__ == "__main__":

    main()

