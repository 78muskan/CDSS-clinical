import json
from pathlib import Path
import pymupdf

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
OUTPUT = BASE_DIR / "data" / "processed" / "documents.json"


def ingest_documents():
    records = []
    files = sorted(RAW_DIR.glob("*.pdf"))

    if not files:
        raise FileNotFoundError("No PDFs found in data/raw")

    for path in files:
        print(f"Processing: {path.name}")

        with pymupdf.open(path) as document:
            for number, page in enumerate(document, 1):
                text = page.get_text("text").strip()

                if text:
                    records.append({
                        "source": path.name,
                        "page": number,
                        "text": text
                    })

    if not records:
        raise ValueError("No readable PDF text found")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Extracted {len(records)} pages")
    return records


if __name__ == "__main__":
    ingest_documents()
