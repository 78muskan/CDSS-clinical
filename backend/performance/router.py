from fastapi import (
    APIRouter,
    Request,
    HTTPException
)

from pydantic import BaseModel
from typing import Literal

from backend.performance.monitor import snapshot

from backend.retrieval import (
    cache_status,
    clear_query_caches
)


router = APIRouter(
    prefix="/performance",
    tags=["System Performance"]
)


def require_admin(request):

    user = getattr(
        request.state,
        "security_user",
        None
    )

    if user is None:

        raise HTTPException(
            401,
            "Authentication required"
        )

    if user["role"] != "administrator":

        raise HTTPException(
            403,
            "Administrator permission required"
        )

    return user


class ClearCacheRequest(BaseModel):

    confirm: Literal[True]


@router.get("/metrics")
def metrics(request: Request):

    require_admin(request)

    return snapshot()


@router.get("/cache")
def cache(request: Request):

    require_admin(request)

    return cache_status()


@router.post("/cache/clear")
def clear_cache(
    request: Request,
    payload: ClearCacheRequest
):

    require_admin(request)

    clear_query_caches()

    return {
        "status": "cleared",
        "cache": cache_status()
    }
