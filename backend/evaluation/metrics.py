import re
import math
from statistics import mean, median


def page_key(item):
    """Identify an evidence unit by document and PDF page."""

    return str(item["source"]), int(item["page"])


def retrieval_metrics(results, relevant_pages, k):
    """Evaluate the first k retrieved chunks against page labels."""

    if k < 1:
        raise ValueError("k must be positive")

    relevant = {
        page_key(item)
        for item in relevant_pages
    }

    if not relevant:
        raise ValueError("Approved relevance labels required")

    seen = set()
    hits = 0
    reciprocal_rank = 0.0
    ranked = []

    for rank, result in enumerate(results[:k], start=1):

        key = page_key(result)

        # Give relevance credit only once per document-page.
        hit = key in relevant and key not in seen

        seen.add(key)

        if hit:
            hits += 1

            if reciprocal_rank == 0:
                reciprocal_rank = 1.0 / rank

        ranked.append({
            "rank": rank,
            "source": key[0],
            "page": key[1],
            "chunk_id": result.get("chunk_id"),
            "similarity": result.get("similarity"),
            "relevant_page": key in relevant,
            "credited_hit": hit
        })

    return {
        "k": k,
        "returned_chunks": len(ranked),
        "relevant_pages": len(relevant),
        "retrieved_relevant_pages": hits,
        "precision": hits / k,
        "recall": hits / len(relevant),
        "reciprocal_rank": reciprocal_rank,
        "hit": int(hits > 0),
        "ranked_results": ranked
    }


def percentile(values, q):

    values = sorted(values)

    if not values:
        return None

    position = (len(values) - 1) * q

    lower = math.floor(position)
    upper = math.ceil(position)

    if lower == upper:
        return values[lower]

    return (
        values[lower]
        + (values[upper] - values[lower])
        * (position - lower)
    )


def timing_summary(values):

    if not values:
        return {
            "count": 0,
            "mean_ms": None,
            "median_ms": None,
            "p95_ms": None
        }

    return {
        "count": len(values),
        "mean_ms": mean(values),
        "median_ms": median(values),
        "p95_ms": percentile(values, 0.95)
    }


def aggregate_metrics(rows, k):

    selected = [
        row for row in rows
        if row["k"] == k
    ]

    if not selected:
        raise ValueError("No evaluation rows available")

    return {
        "k": k,
        "questions": len(selected),
        "precision_at_k": mean(
            row["precision"] for row in selected
        ),
        "recall_at_k": mean(
            row["recall"] for row in selected
        ),
        "mrr_at_k": mean(
            row["reciprocal_rank"] for row in selected
        ),
        "hit_rate_at_k": mean(
            row["hit"] for row in selected
        )
    }


def extract_citations(answer):

    return re.findall(
        r"\[(S\d+)\]",
        answer
    )


def citation_metrics(answer, sources):

    citations = extract_citations(answer)

    available = {
        source["id"]
        for source in sources
        if source.get("id")
    }

    valid = [
        citation
        for citation in citations
        if citation in available
    ]

    invalid = sorted({
        citation
        for citation in citations
        if citation not in available
    })

    return {
        "citation_occurrences": len(citations),
        "valid_occurrences": len(valid),
        "invalid_ids": invalid,
        "citation_validity": (
            len(valid) / len(citations)
            if citations else None
        )
    }


def normalize_text(text):

    return " ".join(
        str(text).split()
    ).casefold()


def grounding_metrics(answer, sources, claims):

    if not claims:
        raise ValueError("At least one reviewed claim is required")

    available = {
        item["id"]: item["text"]
        for item in sources
        if item.get("id")
    }

    cited_ids = set(extract_citations(answer))

    supported = 0
    unsupported = 0
    uncertain = 0

    seen_claims = set()

    for claim in claims:

        statement = normalize_text(claim["claim"])

        if not statement or statement not in normalize_text(answer):
            raise ValueError(
                "Reviewed claim must be an exact excerpt from the answer"
            )

        if statement in seen_claims:
            raise ValueError("Duplicate reviewed claim")

        seen_claims.add(statement)

        label = claim["label"]

        if label == "supported":

            source_id = claim["source_id"]
            quote = normalize_text(claim["evidence_quote"])

            if source_id not in available or source_id not in cited_ids:
                raise ValueError(
                    "Supported claims require an existing cited source ID"
                )

            if len(quote) < 10:
                raise ValueError(
                    "Provide a meaningful supporting evidence excerpt"
                )

            if quote not in normalize_text(available[source_id]):
                raise ValueError(
                    "Supporting quote was not found in the retrieved passage"
                )

            supported += 1

        elif label == "unsupported":
            unsupported += 1

        elif label == "uncertain":
            uncertain += 1

        else:
            raise ValueError("Unknown grounding label")

    total = len(claims)

    return {
        "reviewed_claims": total,
        "supported": supported,
        "unsupported": unsupported,
        "uncertain": uncertain,
        "reviewer_labelled_support_rate": supported / total
    }
