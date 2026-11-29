import time
import json
import getpass
import statistics

from concurrent.futures import ThreadPoolExecutor

import requests


BASE = "http://127.0.0.1:8000"

REQUESTS = 8

WORKERS = 4


def main():

    username = input(
        "Registered username: "
    ).strip()

    password = getpass.getpass(
        "Password: "
    )

    login = requests.post(
        BASE + "/auth/login",
        json={
            "username": username,
            "password": password
        },
        timeout=30
    )

    del password

    login.raise_for_status()

    token = login.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    payload = {
        "question": (
            "What lifestyle interventions are "
            "recommended in hypertension guidelines?"
        ),
        "top_k": 5,
        "synthetic_or_deidentified": True
    }

    def execute(index):

        started = time.perf_counter()

        try:

            response = requests.post(
                BASE + "/evaluation/retrieve",
                headers=headers,
                json=payload,
                timeout=120
            )

            return {
                "request": index,
                "status": response.status_code,
                "latency_ms": (
                    time.perf_counter() - started
                ) * 1000
            }

        except requests.RequestException:

            return {
                "request": index,
                "status": None,
                "latency_ms": (
                    time.perf_counter() - started
                ) * 1000
            }

    try:

        started = time.perf_counter()

        with ThreadPoolExecutor(
            max_workers=WORKERS
        ) as executor:

            results = list(
                executor.map(
                    execute,
                    range(1, REQUESTS + 1)
                )
            )

        elapsed = time.perf_counter() - started

        successful = [
            item for item in results
            if item["status"] == 200
        ]

        summary = {
            "requests": REQUESTS,
            "concurrent_workers": WORKERS,
            "successful": len(successful),
            "failed": REQUESTS - len(successful),
            "wall_time_seconds": elapsed,

            "successful_requests_per_second": (
                len(successful) / elapsed
            ),

            "mean_success_latency_ms": (
                statistics.mean([
                    item["latency_ms"]
                    for item in successful
                ])
                if successful
                else None
            ),

            "results": results
        }

        print(
            json.dumps(
                summary,
                indent=2
            )
        )

        if len(successful) != REQUESTS:

            raise RuntimeError(
                "One or more requests failed"
            )

        print("CONCURRENT REQUEST TEST PASSED")

    finally:

        response = requests.post(
            BASE + "/auth/logout",
            headers=headers,
            timeout=30
        )

        response.raise_for_status()


if __name__ == "__main__":

    main()
