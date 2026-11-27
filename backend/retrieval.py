import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent.parent
INDEX_DIR = BASE_DIR / "data" / "embeddings"


@lru_cache(maxsize=1)
def load_index():
    config = json.loads(
        (INDEX_DIR / "index_config.json").read_text(encoding="utf-8")
    )

    model = SentenceTransformer(config["model"])

    vectors = np.load(
        INDEX_DIR / "vectors.npy",
        allow_pickle=False
    )

    metadata = json.loads(
        (INDEX_DIR / "metadata.json").read_text(encoding="utf-8")
    )

    if len(vectors) != len(metadata):
        raise ValueError("Vector and metadata mismatch")

    return model, vectors, metadata


def semantic_search(question, top_k=5):
    model, vectors, metadata = load_index()

    query_vector = model.encode(
        [question],
        normalize_embeddings=True,
        convert_to_numpy=True
    )[0]

    scores = vectors @ query_vector

    indices = np.argsort(scores)[::-1][:top_k]

    return [
        {
            **metadata[int(index)],
            "similarity": round(float(scores[index]), 4)
        }
        for index in indices
    ]


if __name__ == "__main__":
    question = input("Clinical question: ")

    for result in semantic_search(question):
        print("\nSource:", result["source"])
        print("Page:", result["page"])
        print("Similarity:", result["similarity"])
        print(result["text"])
