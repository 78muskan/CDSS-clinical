import time
import json
import logging

from collections import deque
from threading import Lock

from starlette.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from backend.security import accounts

from backend.security.prompt_guard import (
    suspicious_prompt
)


logger = logging.getLogger(__name__)


PUBLIC_ROUTES = {
    ("GET", "/"),
    ("GET", "/auth/setup/status"),
    ("GET", "/health"),
    ("POST", "/auth/login"),
    ("POST", "/auth/register/doctor"),
    ("POST", "/auth/register/researcher"),
    ("POST", "/auth/setup"),
}


def requires_admin(method, path):

    if (
        path == "/auth/users"
        or path.startswith("/auth/users/")
        or path.startswith("/security/")
    ):
        return True

    if path.startswith("/document-manager"):

        return method not in {
            "GET", "HEAD"
        }

    if path.startswith("/history"):

        return method == "DELETE"

    if path == "/evaluation/annotation":

        return method in {
            "PUT", "POST", "DELETE", "PATCH"
        }

    return False




# Centralized role-based access policy

def role_allowed(role, method, path):



    # Knowledge base read-only access.

    # RBAC-02D: Restrict doctor history to its dedicated API.

    if path == "/doctor" or path.startswith("/doctor/"):

        return (
            role == "doctor"
            and (
                (
                    method == "GET"
                    and (
                        path == "/doctor/history"
                        or path.startswith("/doctor/history/")
                    )
                )
                or (
                    method == "POST"
                    and path == "/doctor/feedback"
                )
            )
        )

    if (
        role in {"doctor", "researcher"}
        and method in {"GET", "HEAD"}
        and (
            path == "/document-manager"
            or path.startswith("/document-manager/")
        )
        and not requires_admin(method, path)
    ):
        return True

    if (
        role == "researcher"
        and method == "GET"
        and path.startswith("/reports/evaluation/")
        and not requires_admin(method, path)
    ):
        return True

    method = method.upper()
    path = path.rstrip("/") or "/"

    if role == "administrator":
        return True

    if role not in {"doctor", "researcher"}:
        return False

    if requires_admin(method, path):
        return False

    common = {
        ("GET", "/auth/me"),
        ("POST", "/auth/logout"),
        ("POST", "/ask"),
        ("GET", "/documents")
    }

    if (method, path) in common:
        return True

    if role == "doctor":
        return False

    if role == "researcher":

        if method == "GET" and path == "/stats":
            return True

        if method == "GET" and (
            path == "/document-manager"
            or path.startswith("/document-manager/")
        ):
            return True

        if path == "/evaluation" or path.startswith(
            "/evaluation/"
        ):
            return True

        return False

    return False


class RateLimiter:

    def __init__(self):

        self.records = {}
        self.lock = Lock()

    def allow(self, key, limit, window=60):

        now = time.monotonic()

        with self.lock:

            expired = [
                current_key
                for current_key, values
                in self.records.items()
                if not values
                or values[-1] <= now - 900
            ]

            for current_key in expired:

                self.records.pop(
                    current_key,
                    None
                )

            if (
                key not in self.records
                and len(self.records) >= 10000
            ):

                return False

            values = self.records.setdefault(
                key,
                deque()
            )

            while (
                values
                and values[0] <= now - window
            ):

                values.popleft()

            if len(values) >= limit:

                return False

            values.append(now)

            return True


def route_label(path):

    # Do not include identifiers, query strings,
    # question content or credentials in audit logs.

    parts = path.strip("/").split("/")

    if not parts or not parts[0]:

        return "/"

    allowed = {
        "ask", "history", "feedback", "health",
        "documents", "document-manager",
        "evaluation", "reports", "auth", "security",
        "stats", "docs", "openapi.json", "redoc"
    }

    if parts[0] not in allowed:

        return "/other"

    return "/" + parts[0]


class SecurityMiddleware:

    def __init__(self, app):

        self.app = app
        self.limiter = RateLimiter()

    async def reject(
        self,
        scope,
        receive,
        send,
        status,
        detail
    ):

        headers = {
            "Cache-Control": "no-store"
        }

        if status == 401:

            headers["WWW-Authenticate"] = "Bearer"

        if status == 429:

            headers["Retry-After"] = "60"

        response = JSONResponse(
            {"detail": detail},
            status_code=status,
            headers=headers
        )

        await response(
            scope, receive, send
        )

    async def record(
        self,
        scope,
        event,
        status,
        user=None
    ):

        try:

            await run_in_threadpool(
                accounts.audit,
                event,
                user["id"] if user else None,
                route_label(scope.get("path", "/")),
                status
            )

        except Exception:

            logger.error(
                "Security audit persistence failed"
            )

    async def __call__(
        self,
        scope,
        receive,
        send
    ):

        if scope["type"] != "http":

            await self.app(
                scope, receive, send
            )

            return

        method = scope.get(
            "method", "GET"
        ).upper()

        path = scope.get(
            "path", "/"
        ).rstrip("/") or "/"

        if method == "OPTIONS":

            await self.app(
                scope, receive, send
            )

            return

        headers = dict(
            scope.get("headers", [])
        )

        client = scope.get("client")

        ip = (
            client[0]
            if client
            else "unknown"
        )

        # Global per-process request limit.
        if not self.limiter.allow(
            ("ip", ip),
            240,
            60
        ):

            await self.reject(
                scope, receive, send,
                429, "Too many requests"
            )

            return

        user = None

        if method == "POST" and path in {'/auth/register/doctor', '/auth/login', '/auth/setup', '/auth/register/researcher'}:

            if not self.limiter.allow(
                ("login", ip),
                5,
                60
            ):

                await self.record(
                    scope,
                    "login_rate_limited",
                    429
                )

                await self.reject(
                    scope, receive, send,
                    429,
                    "Too many login attempts"
                )

                return

        if (method, path) not in PUBLIC_ROUTES:

            authorization = headers.get(
                b"authorization",
                b""
            ).decode("latin-1")

            scheme, _, token = (
                authorization.partition(" ")
            )

            try:

                if scheme.lower() != "bearer":

                    raise accounts.AuthError(
                        "Authentication required"
                    )

                user = await run_in_threadpool(
                    accounts.authenticate_token,
                    token
                )

            except accounts.AuthError:

                await self.record(
                    scope,
                    "authentication_denied",
                    401
                )

                await self.reject(
                    scope, receive, send,
                    401,
                    "Authentication required or session expired"
                )

                return

            if (
                requires_admin(method, path)
                and user["role"] != "administrator"
            ):

                await self.record(
                    scope,
                    "permission_denied",
                    403,
                    user
                )

                await self.reject(
                    scope, receive, send,
                    403,
                    "Administrator permission required"
                )

                return

            # Centralized RBAC enforcement

            if not role_allowed(
                user["role"], method, path
            ):

                await self.record(
                    scope,
                    "role_permission_denied",
                    403,
                    user
                )

                await self.reject(
                    scope, receive, send,
                    403,
                    "Permission denied for account role"
                )

                return

            expensive = (
                method == "POST"
                and path in {
                    "/ask",
                    "/evaluation/benchmark",
                    "/evaluation/answer-audit"
                }
            )

            limit = 10 if expensive else 180

            category = (
                "generation"
                if expensive
                else "general"
            )

            if not self.limiter.allow(
                (category, user["id"]),
                limit,
                60
            ):

                await self.record(
                    scope,
                    "user_rate_limited",
                    429,
                    user
                )

                await self.reject(
                    scope, receive, send,
                    429,
                    "Research request limit reached"
                )

                return

            scope.setdefault(
                "state", {}
            )["security_user"] = user

        # Bound non-PDF request body sizes,
        # including requests without Content-Length.
        if method in {
            "POST", "PUT", "PATCH", "DELETE"
        } and path != "/document-manager/upload":

            body = bytearray()

            while True:

                message = await receive()

                if message["type"] == "http.disconnect":

                    return

                chunk = message.get(
                    "body", b""
                )

                if len(body) + len(chunk) > 524288:

                    await self.reject(
                        scope, receive, send,
                        413,
                        "Request body exceeds 512 KB"
                    )

                    return

                body.extend(chunk)

                if not message.get(
                    "more_body", False
                ):

                    break

            if path in {
                "/ask",
                "/evaluation/retrieve"
            }:

                try:

                    payload = json.loads(body)

                except (
                    ValueError,
                    UnicodeDecodeError
                ):

                    payload = {}

                question = (
                    payload.get("question", "")
                    if isinstance(payload, dict)
                    else ""
                )

                if suspicious_prompt(question):

                    await self.record(
                        scope,
                        "suspicious_prompt_blocked",
                        400,
                        user
                    )

                    await self.reject(
                        scope, receive, send,
                        400,
                        "Request contains an instruction "
                        "override or secret-extraction pattern"
                    )

                    return

            original_receive = receive

            replayed = False

            async def replay():

                nonlocal replayed

                if not replayed:

                    replayed = True

                    return {
                        "type": "http.request",
                        "body": bytes(body),
                        "more_body": False
                    }

                return await original_receive()

            receive = replay

        response_status = None

        async def secure_send(message):

            nonlocal response_status

            if message["type"] == "http.response.start":

                response_status = message["status"]

                output_headers = list(
                    message.get("headers", [])
                )

                output_headers = [
                    (key, value)
                    for key, value in output_headers
                    if key.lower() not in {
                        b"cache-control",
                        b"x-content-type-options",
                        b"referrer-policy"
                    }
                ]

                output_headers.extend([
                    (b"cache-control", b"no-store"),
                    (
                        b"x-content-type-options",
                        b"nosniff"
                    ),
                    (
                        b"referrer-policy",
                        b"no-referrer"
                    )
                ])

                message["headers"] = output_headers

            await send(message)

        try:

            await self.app(
                scope,
                receive,
                secure_send
            )

        finally:

            if (
                user
                and method in {
                    "POST", "PUT", "DELETE", "PATCH"
                }
                and response_status is not None
            ):

                await self.record(
                    scope,
                    "protected_operation",
                    response_status,
                    user
                )
