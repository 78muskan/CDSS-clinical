import os
import time
import math

from collections import deque, Counter
from threading import Lock

import psutil


STARTED = time.monotonic()

PROCESS = psutil.Process(os.getpid())

LOCK = Lock()

# Keep a bounded window of recent requests.
REQUESTS = deque(maxlen=1000)

TOTAL_REQUESTS = 0

LAST_CPU_SAMPLE = None


def route_category(path):

    category = path.strip("/").split("/")[0]

    allowed = {
        "ask",
        "history",
        "health",
        "auth",
        "security",
        "evaluation",
        "reports",
        "documents",
        "document-manager",
        "performance",
        "feedback",
        "stats"
    }

    return (
        category
        if category in allowed
        else "other"
    )


def record_request(
    category,
    method,
    status,
    elapsed_ms
):

    global TOTAL_REQUESTS

    with LOCK:

        TOTAL_REQUESTS += 1

        REQUESTS.append({
            "route": category,
            "method": method,
            "status": status,
            "latency_ms": elapsed_ms,
            "timestamp": time.monotonic()
        })


def percentile(values, fraction):

    if not values:

        return None

    ordered = sorted(values)

    position = max(
        0,
        math.ceil(
            len(ordered) * fraction
        ) - 1
    )

    return round(
        ordered[position],
        3
    )


def summarize(records):

    values = [
        item["latency_ms"]
        for item in records
    ]

    errors = sum(
        item["status"] >= 400
        for item in records
    )

    return {
        "requests": len(records),

        "mean_ms": (
            round(
                sum(values) / len(values),
                3
            )
            if values
            else None
        ),

        "p50_ms": percentile(values, 0.50),

        "p95_ms": percentile(values, 0.95),

        "p99_ms": percentile(values, 0.99),

        "errors": errors,

        "error_rate": (
            errors / len(records)
            if records
            else None
        )
    }


def snapshot():

    global LAST_CPU_SAMPLE

    now = time.monotonic()

    with LOCK:

        records = list(REQUESTS)

        total = TOTAL_REQUESTS

        cpu_times = PROCESS.cpu_times()

        current = (
            now,
            cpu_times.user + cpu_times.system
        )

        cpu_percent = None

        if LAST_CPU_SAMPLE is not None:

            elapsed = (
                current[0] - LAST_CPU_SAMPLE[0]
            )

            if elapsed > 0:

                consumed = (
                    current[1] - LAST_CPU_SAMPLE[1]
                )

                cpu_percent = round(
                    consumed / elapsed * 100,
                    2
                )

        LAST_CPU_SAMPLE = current

    recent = [
        item for item in records
        if item["timestamp"] >= now - 60
    ]

    groups = {}

    for item in records:

        groups.setdefault(
            item["route"],
            []
        ).append(item)

    memory = psutil.virtual_memory()

    window_seconds = min(
        60,
        now - STARTED
    )

    return {
        "uptime_seconds": round(
            now - STARTED,
            2
        ),

        "total_requests": total,

        "sample_capacity": REQUESTS.maxlen,

        "request_summary": summarize(records),

        "requests_last_60_seconds": len(recent),

        "sampled_requests_per_second": (
            round(
                len(recent) / window_seconds,
                3
            )
            if window_seconds > 0
            else None
        ),

        "status_counts": dict(
            Counter(
                str(item["status"])
                for item in records
            )
        ),

        "route_metrics": [
            {
                "route": route,
                **summarize(items)
            }
            for route, items
            in sorted(groups.items())
        ],

        "recent_requests": [
            {
                "route": item["route"],
                "method": item["method"],
                "status": item["status"],
                "latency_ms": round(
                    item["latency_ms"],
                    3
                )
            }
            for item in records[-100:]
        ],

        "resources": {

            "process_cpu_percent": cpu_percent,

            "process_memory_mb": round(
                PROCESS.memory_info().rss
                / 1024 / 1024,
                2
            ),

            "system_memory_percent":
                memory.percent,

            "system_memory_available_mb": round(
                memory.available / 1024 / 1024,
                2
            ),

            "logical_cpu_count":
                psutil.cpu_count()
        }
    }


class PerformanceMiddleware:

    def __init__(self, app):

        self.app = app

    async def __call__(
        self,
        scope,
        receive,
        send
    ):

        if scope["type"] != "http":

            await self.app(
                scope,
                receive,
                send
            )

            return

        started = time.perf_counter()

        status = 500

        async def monitored_send(message):

            nonlocal status

            if message["type"] == "http.response.start":

                status = message["status"]

            await send(message)

        try:

            await self.app(
                scope,
                receive,
                monitored_send
            )

        finally:

            elapsed = (
                time.perf_counter() - started
            ) * 1000

            record_request(
                route_category(
                    scope.get("path", "/")
                ),
                scope.get("method", "GET"),
                status,
                elapsed
            )
