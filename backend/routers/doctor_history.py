
from fastapi import (
    APIRouter,
    HTTPException,
    Request,
    Query
)

from backend.db import (
    get_owned_history,
    get_owned_query
)

router = APIRouter(
    prefix="/doctor",
    tags=["Doctor Workspace"]
)


def doctor_identity(request: Request) -> int:

    user = getattr(
        request.state,
        "security_user",
        None
    )

    if not isinstance(user, dict):

        raise HTTPException(
            401,
            "Authentication required"
        )

    if user.get("role") != "doctor":

        raise HTTPException(
            403,
            "Doctor permission required"
        )

    user_id = user.get("id")

    if type(user_id) is not int or user_id <= 0:

        raise HTTPException(
            401,
            "Invalid account identity"
        )

    return user_id


@router.get("/history")
def doctor_history(
    request: Request,
    search: str = Query(
        default="",
        max_length=200
    ),
    limit: int = Query(
        default=50,
        ge=1,
        le=200
    ),
    offset: int = Query(
        default=0,
        ge=0
    )
):

    owner = doctor_identity(request)

    return get_owned_history(
        owner,
        search=search,
        limit=limit,
        offset=offset
    )


@router.get("/history/{query_id}")
def doctor_history_item(
    query_id: int,
    request: Request
):

    owner = doctor_identity(request)

    result = get_owned_query(
        query_id,
        owner
    )

    if result is None:

        raise HTTPException(
            404,
            "Query not found"
        )

    return result


@router.get("/history/{query_id}/evidence")
def doctor_query_evidence(
    query_id: int,
    request: Request
):

    owner = doctor_identity(request)

    result = get_owned_query(
        query_id,
        owner
    )

    if result is None:

        raise HTTPException(
            404,
            "Query not found"
        )

    return {
        "query_id": query_id,
        "sources": result.get("sources", [])
    }



from typing import Literal
from pydantic import BaseModel, Field
from backend.db import save_owned_feedback


class DoctorFeedbackRequest(BaseModel):

    query_id: int = Field(gt=0)
    feedback: Literal["helpful", "not_helpful"]


@router.post("/feedback")
def doctor_feedback(
    payload: DoctorFeedbackRequest,
    request: Request
):

    owner = doctor_identity(request)

    success = save_owned_feedback(
        payload.query_id,
        owner,
        payload.feedback
    )

    if not success:
        raise HTTPException(
            404,
            "Query not found"
        )

    return {"status": "saved"}
