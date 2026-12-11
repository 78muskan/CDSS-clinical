from fastapi import Request

import logging
import sqlite3

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from groq import APITimeoutError, APIConnectionError, RateLimitError

from backend.config import (
    APP_NAME,
    APP_VERSION,
    ALLOWED_ORIGINS,
    DISCLAIMER
)

from backend.schemas import (
    QuestionRequest,
    AnswerResponse,
    FeedbackRequest
)

from backend.db import (
    init_db,
    get_history,
    get_query,
    delete_query,
    clear_history,
    save_feedback
)

from backend.services.clinical_service import (
    process_question
)

from backend.services.system_service import (
    get_health,
    get_documents,
    get_dashboard_statistics
)


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description="Academic evidence-based RAG prototype",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"]
)


@app.get("/")
def root():
    return {
        "application": APP_NAME,
        "version": APP_VERSION,
        "disclaimer": DISCLAIMER
    }


@app.get("/health")
def health():
    return get_health()


@app.post(
    "/ask",
    response_model=AnswerResponse
)
def ask(
    request: QuestionRequest,
    http_request: Request
):

    authenticated_user = getattr(
        http_request.state,
        "security_user",
        None
    )

    owner_user_id = None

    if authenticated_user is not None:

        owner_user_id = authenticated_user.get("id")

        if (
            type(owner_user_id) is not int
            or owner_user_id <= 0
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid account identity"
            )


    if not get_health()["index_ready"]:
        raise HTTPException(
            status_code=503,
            detail="Medical index is not available"
        )

    try:
        return process_question(
            request.question,
            request.top_k,
            owner_user_id=owner_user_id
        )

    except APITimeoutError:
        raise HTTPException(
            status_code=504,
            detail="AI generation timed out"
        )

    except RateLimitError:
        raise HTTPException(
            status_code=429,
            detail="AI service rate limit reached"
        )

    except APIConnectionError:
        raise HTTPException(
            status_code=503,
            detail="AI service unavailable"
        )

    except sqlite3.Error:
        logger.error("Query persistence failed")

        raise HTTPException(
            status_code=503,
            detail="Query database unavailable"
        )

    except Exception as exc:
        logger.error(
            "Clinical request failed: %s",
            type(exc).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Clinical request could not be processed"
        )


@app.get("/stats")
def stats():
    return get_dashboard_statistics()


@app.get("/documents")
def documents():
    return get_documents()


@app.get("/history")
def history(
    search: str = Query(default="", max_length=200),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0)
):
    return get_history(
        search=search,
        limit=limit,
        offset=offset
    )


@app.get("/history/{query_id}")
def history_item(query_id: int):

    result = get_query(query_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Query not found"
        )

    return result


@app.delete("/history/{query_id}")
def remove_history_item(query_id: int):

    if not delete_query(query_id):
        raise HTTPException(
            status_code=404,
            detail="Query not found"
        )

    return {
        "status": "deleted"
    }


@app.delete("/history")
def remove_all_history(
    confirm: bool = Query(default=False)
):
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Explicit confirmation is required"
        )

    deleted = clear_history()

    return {
        "status": "cleared",
        "deleted_records": deleted
    }


@app.post("/feedback")
def feedback(request: FeedbackRequest):

    success = save_feedback(
        request.query_id,
        request.feedback
    )

    if not success:
        raise HTTPException(
            status_code=404,
            detail="Query not found"
        )

    return {
        "status": "saved"
    }
