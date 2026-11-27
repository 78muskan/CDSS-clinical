import logging

from fastapi import APIRouter, HTTPException

from backend.schemas import QuestionRequest

from backend.retrieval import semantic_search

from backend.evaluation import service, store

from backend.evaluation.schemas import (
    AnnotationRequest,
    BenchmarkRequest,
    AnswerAuditRequest,
    GroundingReviewRequest
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/evaluation",
    tags=["RAG Evaluation"]
)


def execute(function, *args):

    try:

        return function(*args)

    except KeyError as exc:

        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except Exception as exc:

        logger.error(
            "Evaluation failed in %s: %s",
            function.__name__,
            type(exc).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Evaluation operation failed. Check the backend terminal."
        ) from exc


@router.get("/dataset")
def get_dataset():

    return execute(service.dataset_status)


@router.get("/pages")
def get_pages():

    return execute(service.available_pages)


@router.get("/page")
def get_page(source: str, page: int):

    return execute(
        service.inspect_page,
        source,
        page
    )


@router.put("/annotation")
def annotate(request: AnnotationRequest):

    return execute(
        service.annotate,
        request
    )


@router.post("/retrieve")
def retrieve(request: QuestionRequest):

    import time

    started = time.perf_counter()

    results = execute(
        semantic_search,
        request.question,
        request.top_k
    )

    return {
        "question": request.question,
        "requested_k": request.top_k,
        "returned_chunks": len(results),
        "latency_ms": (
            time.perf_counter() - started
        ) * 1000,
        "sources": results
    }


@router.post("/benchmark")
def benchmark(request: BenchmarkRequest):

    return execute(
        service.run_benchmark,
        request
    )


@router.post("/answer-audit")
def answer_audit(request: AnswerAuditRequest):

    return execute(
        service.run_answer_audit,
        request
    )


@router.post("/grounding-review")
def grounding_review(request: GroundingReviewRequest):

    return execute(
        service.review_grounding,
        request
    )


@router.get("/runs")
def runs():

    return execute(store.list_runs)


@router.get("/runs/{run_id}")
def run_detail(run_id: str):

    return execute(
        store.get_run,
        run_id
    )
