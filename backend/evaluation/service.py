import hashlib
import json
import time
from pathlib import Path

from backend.retrieval import (
    INDEX_DIR,
    semantic_search,
    load_index
)

from backend.evaluation import store
from backend.retrieval import bypass_retrieval_cache

from backend.evaluation.metrics import (
    page_key,
    retrieval_metrics,
    aggregate_metrics,
    timing_summary,
    citation_metrics,
    grounding_metrics
)


ROOT = Path(__file__).resolve().parents[2]

DATASET = ROOT / "evaluation" / "questions.json"


def file_fingerprint(paths):

    digest = hashlib.sha256()

    for path in paths:

        digest.update(path.name.encode("utf-8"))
        digest.update(b"\0")

        file_digest = hashlib.sha256()

        with path.open("rb") as handle:

            for block in iter(
                lambda: handle.read(1024 * 1024),
                b""
            ):
                file_digest.update(block)

        digest.update(file_digest.digest())

    return digest.hexdigest()


def context():

    questions = json.loads(
        DATASET.read_text(encoding="utf-8-sig")
    )

    ids = [item["id"] for item in questions]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate question IDs")

    index_paths = [
        INDEX_DIR / "metadata.json",
        INDEX_DIR / "vectors.npy",
        INDEX_DIR / "index_config.json"
    ]

    dataset_hash = file_fingerprint([DATASET])
    index_hash = file_fingerprint(index_paths)

    config = json.loads(
        index_paths[2].read_text(encoding="utf-8-sig")
    )

    return {
        "questions": questions,
        "dataset_hash": dataset_hash,
        "index_hash": index_hash,
        "embedding_model": config["model"]
    }


def verify_version(request, current):

    if (
        request.dataset_hash != current["dataset_hash"]
        or request.index_hash != current["index_hash"]
    ):
        raise ValueError(
            "Dataset or index changed. Refresh and review annotations again."
        )


def get_question(current, question_id):

    for question in current["questions"]:

        if question["id"] == question_id:
            return question

    raise KeyError("Evaluation question not found")


def read_metadata():

    return json.loads(
        (INDEX_DIR / "metadata.json").read_text(
            encoding="utf-8-sig"
        )
    )


def available_pages():

    metadata = read_metadata()

    pages = {}

    for item in metadata:

        key = page_key(item)

        pages[key] = pages.get(key, 0) + 1

    return [
        {
            "source": source,
            "page": page,
            "chunks": count
        }
        for (source, page), count in sorted(
            pages.items()
        )
    ]


def inspect_page(source, page):

    chunks = [
        item
        for item in read_metadata()
        if page_key(item) == (source, page)
    ]

    if not chunks:
        raise KeyError("Indexed page not found")

    return {
        "source": source,
        "page": page,
        "chunks": chunks
    }


def dataset_status():

    current = context()

    annotations = store.get_annotations(
        current["dataset_hash"],
        current["index_hash"]
    )

    questions = []

    for item in current["questions"]:

        questions.append({
            **item,
            "annotation": annotations.get(item["id"])
        })

    approved = sum(
        item.get("annotation") is not None
        and item["annotation"]["decision"] == "answerable"
        and item["annotation"]["review_complete"]
        for item in questions
    )

    excluded = sum(
        item.get("annotation") is not None
        and item["annotation"]["decision"] == "out_of_scope"
        and item["annotation"]["review_complete"]
        for item in questions
    )

    return {
        **current,
        "questions": questions,
        "approved_questions": approved,
        "out_of_scope_questions": excluded,
        "pending_questions": len(questions) - approved - excluded
    }


def annotate(request):

    current = context()

    verify_version(request, current)

    get_question(
        current,
        request.question_id
    )

    pages = {
        page_key(item)
        for item in available_pages()
    }

    selected = {
        page_key(item.model_dump())
        for item in request.relevant_pages
    }

    if not selected.issubset(pages):
        raise ValueError(
            "Annotation references pages outside the current index"
        )

    if request.decision == "answerable":

        if not selected or not request.review_complete:
            raise ValueError(
                "Approved questions require relevant pages and completed review"
            )

    if request.decision == "out_of_scope":

        if selected or not request.review_complete:
            raise ValueError(
                "Out-of-scope labels require no relevant pages and completed review"
            )

    payload = {
        "relevant_pages": [
            {"source": source, "page": page}
            for source, page in sorted(selected)
        ],
        "decision": request.decision,
        "review_complete": request.review_complete,
        "notes": request.notes.strip()
    }

    if len(payload["notes"]) < 10:
        raise ValueError("Meaningful annotation notes required")

    store.save_annotation(
        request.question_id,
        current["dataset_hash"],
        current["index_hash"],
        payload
    )

    return payload


def run_benchmark(request):

    with bypass_retrieval_cache():

        return _run_uncached_benchmark(request)


def _run_uncached_benchmark(request):

    current = context()

    verify_version(request, current)

    annotations = store.get_annotations(
        current["dataset_hash"],
        current["index_hash"]
    )

    approved = [
        question
        for question in current["questions"]
        if (
            question["id"] in annotations
            and annotations[question["id"]]["decision"] == "answerable"
            and annotations[question["id"]]["review_complete"]
        )
    ]

    if not approved:

        raise ValueError(
            "No approved ground-truth questions. Complete evidence annotation first."
        )

    ks = sorted(set(request.top_k_values))
    maximum_k = max(ks)

    # Measure index/model access separately.
    # This may be a cache hit if the model was loaded earlier.
    started = time.perf_counter()

    load_index()

    model_access_ms = (
        time.perf_counter() - started
    ) * 1000

    # Warm up embedding inference.
    # Exclude warm-up from the reported retrieval timings.
    semantic_search(
        approved[0]["question"],
        top_k=maximum_k
    )

    rows = []
    timings = []
    ranking_changes = []

    for question in approved:

        question_id = question["id"]

        reference_ranking = None
        first_results = None

        for repeat in range(request.repeats):

            started = time.perf_counter()

            results = semantic_search(
                question["question"],
                top_k=maximum_k
            )

            elapsed_ms = (
                time.perf_counter() - started
            ) * 1000

            timings.append({
                "question_id": question_id,
                "repeat": repeat + 1,
                "requested_k": maximum_k,
                "latency_ms": elapsed_ms
            })

            ranking = [
                (
                    item.get("chunk_id"),
                    page_key(item)
                )
                for item in results
            ]

            if repeat == 0:

                reference_ranking = ranking
                first_results = results

            elif ranking != reference_ranking:

                ranking_changes.append({
                    "question_id": question_id,
                    "repeat": repeat + 1
                })

        relevant_pages = annotations[
            question_id
        ]["relevant_pages"]

        for k in ks:

            result = retrieval_metrics(
                first_results,
                relevant_pages,
                k
            )

            rows.append({
                "question_id": question_id,
                "question": question["question"],
                "category": question["category"],
                **result
            })

    summary = [
        aggregate_metrics(rows, k)
        for k in ks
    ]

    # Detect unexpected file changes during benchmarking.
    ending_context = context()

    verify_version(request, ending_context)

    return store.save_run(
        "retrieval",
        {
            "dataset_hash": current["dataset_hash"],
            "index_hash": current["index_hash"],
            "embedding_model": current["embedding_model"],
            "metric_unit": (
                "Unique relevant document-pages "
                "within top-k chunk positions"
            ),
            "dataset_questions": len(current["questions"]),
            "approved_questions": len(approved),
            "question_ids": [
                item["id"] for item in approved
            ],
            "annotation_snapshot": {
                item["id"]: annotations[item["id"]]
                for item in approved
            },
            "top_k_values": ks,
            "repeats": request.repeats,
            "model_access_ms": model_access_ms,
            "latency_requested_k": maximum_k,
            "query_cache_mode": "bypassed",
            "latency": timing_summary([
                item["latency_ms"]
                for item in timings
            ]),
            "timing_records": timings,
            "ranking_changes": ranking_changes,
            "summary": summary,
            "details": rows
        }
    )


def run_answer_audit(request):

    with bypass_retrieval_cache():

        return _run_uncached_answer_audit(request)


def _run_uncached_answer_audit(request):

    from backend.generator import generate_answer

    current = context()

    verify_version(request, current)

    question = get_question(
        current,
        request.question_id
    )

    started = time.perf_counter()

    answer = generate_answer(
        question["question"],
        top_k=request.top_k
    )

    elapsed_ms = (
        time.perf_counter() - started
    ) * 1000

    citation = citation_metrics(
        answer["answer"],
        answer["sources"]
    )

    verify_version(request, context())

    return store.save_run(
        "answer_audit",
        {
            "dataset_hash": current["dataset_hash"],
            "index_hash": current["index_hash"],
            "question_id": question["id"],
            "question": question["question"],
            "top_k": request.top_k,
            "measured_latency_ms": elapsed_ms,
            "result": answer,
            "citation": citation
        }
    )


def review_grounding(request):

    record = store.get_run(
        request.audit_id
    )

    if record["kind"] != "answer_audit":

        raise ValueError(
            "Grounding review requires an answer audit record"
        )

    result = record["data"]["result"]

    if result["status"] != "generated":

        raise ValueError(
            "Insufficient-evidence responses require a separate abstention review"
        )

    claims = [
        item.model_dump()
        for item in request.claims
    ]

    metrics = grounding_metrics(
        result["answer"],
        result["sources"],
        claims
    )

    return store.save_run(
        "grounding_review",
        {
            "audit_id": record["id"],
            "dataset_hash": record["data"]["dataset_hash"],
            "index_hash": record["data"]["index_hash"],
            "reviewed_all_factual_claims": True,
            "claims": claims,
            "metrics": metrics,
            "citation": record["data"]["citation"]
        }
    )
