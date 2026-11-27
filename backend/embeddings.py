import json
import os
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

MODEL_NAME = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/all-MiniLM-L6-v2"
)

INPUT = BASE_DIR / "data" / "chunks" / "chunks.json"
OUTPUT = BASE_DIR / "data" / "embeddings"


def create_embeddings():
    records = json.loads(
        INPUT.read_text(encoding="utf-8")
    )

    if not records:
        raise ValueError("Empty chunk dataset")

    model = SentenceTransformer(MODEL_NAME)

    vectors = model.encode(
        [item["text"] for item in records],
        batch_size=32,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True
    )

    OUTPUT.mkdir(parents=True, exist_ok=True)

    np.save(OUTPUT / "vectors.npy", vectors)

    (OUTPUT / "metadata.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    (OUTPUT / "index_config.json").write_text(
        json.dumps({"model": MODEL_NAME}),
        encoding="utf-8"
    )

    print(f"Embedding shape: {vectors.shape}")
    print("Vector index created successfully")


if __name__ == "__main__":
    create_embeddings()
