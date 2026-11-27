import json
from collections import defaultdict

from backend.config import RAW_DIR, INDEX_DIR
from backend.db import get_query_statistics, get_history


def get_health() -> dict:
    """Check application and index-file availability."""

    required = [
        "vectors.npy",
        "metadata.json",
        "index_config.json"
    ]

    files = {
        name: (INDEX_DIR / name).is_file()
        for name in required
    }

    return {
        "status": "online",
        "index_ready": all(files.values()),
        "index_files": files
    }


def get_documents() -> list[dict]:
    """Read document information from the existing vector index."""

    metadata_path = INDEX_DIR / "metadata.json"

    if not metadata_path.exists():
        return []

    metadata = json.loads(
        metadata_path.read_text(
            encoding="utf-8"
        )
    )

    grouped = defaultdict(
        lambda: {
            "chunks": 0,
            "pages": set()
        }
    )

    for record in metadata:

        source = record["source"]

        grouped[source]["chunks"] += 1

        page = record.get("page")

        if isinstance(page, int) and page > 0:
            grouped[source]["pages"].add(page)

    documents = []

    for name, item in grouped.items():

        documents.append({
            "source": name,
            "chunks": item["chunks"],
            "indexed_pages": len(item["pages"]),
            "status": "indexed"
        })

    return sorted(
        documents,
        key=lambda item: item["source"]
    )


def get_dashboard_statistics() -> dict:
    """Return actual counts and measured query statistics."""

    documents = get_documents()

    raw_pdf_count = sum(
        1 for file in RAW_DIR.glob("*.pdf")
        if file.is_file()
    )

    statistics = get_query_statistics()

    recent_activity = [
        {
            "id": item["id"],
            "status": item["status"],
            "created_at": item["created_at"],
            "latency": item["latency"]
        }
        for item in get_history(limit=5)
    ]

    return {
        "medical_pdfs": raw_pdf_count,
        "indexed_documents": len(documents),

        "indexed_chunks": sum(
            item["chunks"]
            for item in documents
        ),

        "indexed_pages": sum(
            item["indexed_pages"]
            for item in documents
        ),

        "queries": statistics,

        "health": get_health(),

        "recent_activity": recent_activity
    }
