import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT = BASE_DIR / "data" / "processed" / "documents.json"
OUTPUT = BASE_DIR / "data" / "chunks" / "chunks.json"


def split_text(text, size=150, overlap=30):
    if not 0 <= overlap < size:
        raise ValueError("Invalid chunk overlap")

    words = text.split()
    chunks = []
    start = 0

    while start < len(words):
        end = min(start + size, len(words))
        chunks.append(" ".join(words[start:end]))

        if end == len(words):
            break

        start = end - overlap

    return chunks


def create_chunks():
    documents = json.loads(
        INPUT.read_text(encoding="utf-8")
    )

    records = []

    for doc in documents:
        for text in split_text(doc["text"]):
            records.append({
                "chunk_id": len(records),
                "source": doc["source"],
                "page": doc["page"],
                "text": text
            })

    if not records:
        raise ValueError("No chunks generated")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Created {len(records)} chunks")
    return records


if __name__ == "__main__":
    create_chunks()
