import getpass
import requests


BACKEND = "http://127.0.0.1:8000"

FRONTEND = "http://127.0.0.1:5173"

PROXY = FRONTEND + "/api"

STREAMLIT = "http://127.0.0.1:8501"


def passed(message):

    print("PASS:", message)


def main():

    session = requests.Session()

    session.trust_env = False

    health = session.get(
        BACKEND + "/health",
        timeout=15
    )

    health.raise_for_status()

    assert health.json()["status"] == "online"

    assert health.json()["index_ready"]

    passed("FastAPI and index files available")

    frontend = session.get(
        FRONTEND,
        timeout=15
    )

    frontend.raise_for_status()

    assert "text/html" in frontend.headers.get(
        "Content-Type", ""
    )

    passed("Production React frontend available")

    proxy_health = session.get(
        PROXY + "/health",
        timeout=15
    )

    proxy_health.raise_for_status()

    assert proxy_health.json()["index_ready"]

    passed("Nginx API reverse proxy working")

    dashboard = session.get(
        STREAMLIT + "/_stcore/health",
        timeout=15
    )

    assert dashboard.status_code == 200

    passed("Streamlit health endpoint working")

    for address in [
        BACKEND,
        PROXY
    ]:

        unauthorized = session.get(
            address + "/history",
            timeout=15
        )

        assert unauthorized.status_code == 401

    passed("Unauthenticated access blocked")

    # Synthetic invalid input, not a real password.

    probe = "synthetic-validation-probe-" * 10

    invalid = session.post(
        PROXY + "/auth/login",
        json={
            "username": "software-test",
            "password": probe
        },
        timeout=15
    )

    assert invalid.status_code == 422

    assert probe not in invalid.text

    passed("Sensitive validation input redacted")

    username = input(
        "Registered username: "
    ).strip()

    password = getpass.getpass(
        "Password: "
    )

    if not username or not password:

        raise ValueError(
            "Username and password are required"
        )

    login = session.post(
        PROXY + "/auth/login",
        json={
            "username": username,
            "password": password
        },
        timeout=30
    )

    del password

    if login.status_code != 200:

        raise RuntimeError(
            f"Login failed: HTTP {login.status_code}"
        )

    token = login.json()["access_token"]

    session.headers.update({
        "Authorization": f"Bearer {token}"
    })

    passed("JWT login through Nginx")

    try:

        profile = session.get(
            PROXY + "/auth/me",
            timeout=15
        )

        profile.raise_for_status()

        user = profile.json()

        print("Authenticated role:", user["role"])

        passed("Authorization header forwarded")

        history = session.get(
            PROXY + "/history",
            timeout=30
        )

        history.raise_for_status()

        records = history.json()

        assert isinstance(records, list)

        print(
            "Recent research records:",
            len(records)
        )

        passed("Persisted research database accessible")

        users = session.get(
            PROXY + "/auth/users",
            timeout=15
        )

        expected = (
            200
            if user["role"] == "administrator"
            else 403
        )

        assert users.status_code == expected

        passed("Role-based account permissions")

        performance = session.get(
            PROXY + "/performance/metrics",
            timeout=30
        )

        assert performance.status_code == expected

        passed("Performance API permissions")

        dataset = session.get(
            PROXY + "/evaluation/dataset",
            timeout=30
        )

        dataset.raise_for_status()

        assert isinstance(
            dataset.json()["questions"],
            list
        )

        passed("Evaluation dataset available")

        documents = session.get(
            PROXY + "/document-manager",
            timeout=30
        )

        documents.raise_for_status()

        documents = documents.json()

        assert documents

        indexed = [
            item
            for item in documents
            if item["status"] == "indexed"
        ]

        assert indexed

        preview = session.get(
            PROXY + "/document-manager/preview",
            params={
                "name": indexed[0]["name"]
            },
            timeout=60
        )

        preview.raise_for_status()

        assert preview.content.startswith(
            b"%PDF-"
        )

        passed("Authenticated medical PDF preview")

        print(
            "Testing embedding retrieval. "
            "First use may download model weights."
        )

        retrieval = session.post(
            PROXY + "/evaluation/retrieve",
            json={
                "question": (
                    "What lifestyle interventions are "
                    "recommended in hypertension guidelines?"
                ),
                "top_k": 5,
                "synthetic_or_deidentified": True
            },
            timeout=250
        )

        retrieval.raise_for_status()

        result = retrieval.json()

        assert result.get("sources")

        passed("Medical evidence retrieval working")

        print(
            "Retrieved passages:",
            len(result["sources"])
        )

        if records:

            query_id = records[0]["id"]

            for report_type in [
                "query",
                "evidence"
            ]:

                pdf = session.get(
                    PROXY
                    + f"/reports/{report_type}/{query_id}",
                    timeout=120
                )

                pdf.raise_for_status()

                assert pdf.content.startswith(
                    b"%PDF-"
                )

                passed(
                    f"Authenticated {report_type} PDF report"
                )

        else:

            print(
                "SKIPPED: PDF report test requires "
                "an existing saved research query"
            )

    finally:

        logout = session.post(
            PROXY + "/auth/logout",
            timeout=30
        )

        logout.raise_for_status()

        revoked = session.get(
            BACKEND + "/history",
            timeout=15
        )

        assert revoked.status_code == 401

        session.close()

        passed("Logout revoked server-side session")

    print("\nDEPLOYMENT VERIFICATION COMPLETED")


if __name__ == "__main__":

    main()
