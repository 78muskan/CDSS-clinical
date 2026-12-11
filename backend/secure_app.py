from starlette.middleware.cors import CORSMiddleware

from backend.config import ALLOWED_ORIGINS

from backend.security import accounts

from backend.security.router import (
    router as security_router
)

from backend.security.middleware import (
    SecurityMiddleware
)

# Refuse startup if the signing key is unavailable.
accounts.secret()

accounts.initialize()

# Reuse every existing application route and
# retain index recovery and document management.
from backend.document_app import app as original_app


if "/auth/login" in original_app.openapi()["paths"]:

    raise RuntimeError(
        "Authentication routes are already registered"
    )

original_app.include_router(
    security_router
)

from backend.performance.router import router as performance_router
from backend.performance.monitor import PerformanceMiddleware

original_app.include_router(performance_router)

from backend.security.local_setup import router as local_setup_router
original_app.include_router(local_setup_router)

from backend.routers.doctor_history import (
    router as doctor_history_router
)

original_app.include_router(
    doctor_history_router
)

original_app.openapi_schema = None



from fastapi.exceptions import RequestValidationError
from starlette.responses import JSONResponse


@original_app.exception_handler(RequestValidationError)
async def sanitized_validation_error(request, exc):

    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {
                    "loc": list(error.get("loc", [])),
                    "type": error.get(
                        "type",
                        "validation_error"
                    )
                }
                for error in exc.errors()
            ]
        }
    )


# Security is evaluated before the existing
# index-sensitive application middleware.
secured = SecurityMiddleware(
    original_app
)

# Outer CORS layer handles browser preflight
# requests and security error responses.
app = CORSMiddleware(
    secured,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=[
        "GET",
        "HEAD",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS"
    ],
    allow_headers=[
        "Authorization",
        "Content-Type"
    ],
    expose_headers=[
        "Content-Disposition"
    ]
)


# Phase 12 - API performance monitoring

app = PerformanceMiddleware(app)
