import inspect

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool
from fastapi.encoders import jsonable_encoder

from backend.evaluation.store import get_run

from backend.reports.pdf_engine import (
    research_report,
    evaluation_report
)


def create_report_router(application):

    router = APIRouter(
        prefix="/reports",
        tags=["Research Reports"]
    )

    def pdf_response(content, filename):

        return Response(
            content=content,
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f'inline; filename="{filename}"',
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff"
            }
        )

    async def read_history_record(query_id):

        # Reuse the existing history endpoint.
        from backend.api import app as original_app

        endpoint = None

        for route in original_app.routes:

            if (
                getattr(route, "path", None)
                == "/history/{query_id}"
                and "GET" in getattr(route, "methods", set())
            ):

                endpoint = route.endpoint
                break

        if endpoint is None:

            raise HTTPException(
                503,
                "History endpoint requires adapter inspection"
            )

        signature = inspect.signature(endpoint)

        if list(signature.parameters) != ["query_id"]:

            raise HTTPException(
                503,
                "History endpoint signature requires adapter inspection"
            )

        if inspect.iscoroutinefunction(endpoint):

            record = await endpoint(query_id=query_id)

        else:

            record = await run_in_threadpool(
                endpoint,
                query_id=query_id
            )

        record = jsonable_encoder(record)

        if not isinstance(record, dict):

            raise HTTPException(
                503,
                "Unexpected history record structure"
            )

        if "question" not in record:

            raise HTTPException(
                503,
                "Unexpected history response schema"
            )

        return record

    @router.get("/query/{query_id}")
    async def query_report(query_id: int):

        record = await read_history_record(query_id)

        content = await run_in_threadpool(
            research_report,
            record
        )

        return pdf_response(
            content,
            f"clinical-research-{query_id}.pdf"
        )

    @router.get("/evidence/{query_id}")
    async def evidence_report(query_id: int):

        record = await read_history_record(query_id)

        content = await run_in_threadpool(
            research_report,
            record,
            True
        )

        return pdf_response(
            content,
            f"medical-evidence-{query_id}.pdf"
        )

    @router.get("/evaluation/{run_id}")
    def saved_evaluation_report(run_id: str):

        try:

            record = get_run(run_id)

        except KeyError as exc:

            raise HTTPException(
                404,
                "Evaluation record not found"
            ) from exc

        try:

            content = evaluation_report(record)

        except ValueError as exc:

            raise HTTPException(
                400,
                str(exc)
            ) from exc

        return pdf_response(
            content,
            f"rag-evaluation-{record['id']}.pdf"
        )

    return router
