from pathlib import Path

from starlette.responses import JSONResponse

from backend.services.index_service import IndexManager

from backend.routers.documents import create_document_router
from backend.config import ALLOWED_ORIGINS


ROOT = Path(__file__).resolve().parent.parent

manager = IndexManager(ROOT)

# Recover an interrupted transaction before serving requests.
manager.recover()

# Reuse the original FastAPI instance and all existing endpoints.
from backend.api import app


class IndexGateMiddleware:

    def __init__(self, app, manager: IndexManager):
        self.app = app
        self.manager = manager

    async def __call__(self, scope, receive, send):

        if (
            scope["type"] != "http"
            or scope.get("method") == "OPTIONS"
            or scope.get("path") == "/document-manager/status"
        ):
            await self.app(scope, receive, send)
            return

        async with self.manager.gate:

            if self.manager.journal.exists():

                headers = {}

                request_headers = dict(
                    scope.get("headers", [])
                )

                origin = request_headers.get(
                    b"origin",
                    b""
                ).decode("latin-1")

                if origin in ALLOWED_ORIGINS:

                    headers["Access-Control-Allow-Origin"] = origin
                    headers["Vary"] = "Origin"

                response = JSONResponse(
                    {
                        "detail": (
                            "Knowledge index recovery is required"
                        )
                    },
                    status_code=503,
                    headers=headers
                )

                await response(scope, receive, send)
                return

            await self.app(scope, receive, send)


app.include_router(
    create_document_router(manager)
)

app.add_middleware(
    IndexGateMiddleware,
    manager=manager
)

# Phase 8 - RAG evaluation extension

from backend.routers.evaluation import router as evaluation_router

app.include_router(evaluation_router)


# Phase 10 - Professional PDF Reports

from backend.routers.reports import create_report_router

app.include_router(create_report_router(app))
