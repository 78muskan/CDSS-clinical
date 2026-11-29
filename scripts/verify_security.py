import getpass
import requests


BASE = "http://127.0.0.1:8000"


def verify():

    health = requests.get(
        BASE + "/health",
        timeout=10
    )

    assert health.status_code == 200

    print("PASS: Public health endpoint")

    unauthorized = requests.get(
        BASE + "/history",
        timeout=10
    )

    assert unauthorized.status_code == 401

    print("PASS: Unauthenticated history access blocked")

    while True:

        username = input("Username: ").strip()

        if 1 <= len(username) <= 40:
            break

        print("Enter a valid registered username.")

    while True:

        password = getpass.getpass("Password: ")

        if 1 <= len(password) <= 128:
            break

        print("Password cannot be empty or exceed 128 characters.")

    response = requests.post(
        BASE + "/auth/login",
        json={
            "username": username,
            "password": password
        },
        timeout=30
    )

    del password

    if response.status_code == 422:

        print("Login request validation failed.")

        try:

            errors = response.json().get("detail", [])

            if isinstance(errors, list):

                for error in errors:

                    if isinstance(error, dict):

                        print(
                            "Field:",
                            error.get("loc"),
                            "| Error:",
                            error.get("type")
                        )

        except ValueError:

            pass

    if response.status_code != 200:

        raise RuntimeError(
            f"Login failed: HTTP {response.status_code}"
        )

    login = response.json()

    session = requests.Session()

    session.headers.update({
        "Authorization":
            f"Bearer {login['access_token']}"
    })

    print("PASS: Authentication successful")

    try:

        profile = session.get(
            BASE + "/auth/me",
            timeout=10
        )

        profile.raise_for_status()

        user = profile.json()

        print("Username:", user["username"])
        print("Role:", user["role"])

        history = session.get(
            BASE + "/history",
            timeout=30
        )

        assert history.status_code == 200

        print("PASS: Authenticated research access")

        accounts = session.get(
            BASE + "/auth/users",
            timeout=30
        )

        expected = (
            200
            if user["role"] == "administrator"
            else 403
        )

        assert accounts.status_code == expected

        print("PASS: Role-based access control")

        if user["role"] == "administrator":

            audit = session.get(
                BASE + "/security/audit",
                timeout=30
            )

            assert audit.status_code == 200

            print("PASS: Administrator audit access")

        else:

            audit = session.get(
                BASE + "/security/audit",
                timeout=30
            )

            assert audit.status_code == 403

            print("PASS: Researcher audit access blocked")

    finally:

        logout = session.post(
            BASE + "/auth/logout",
            timeout=30
        )

        assert logout.status_code == 200

        revoked = session.get(
            BASE + "/history",
            timeout=10
        )

        assert revoked.status_code == 401

        session.close()

        print("PASS: Logout revoked server-side session")

    print("\nLIVE SECURITY VERIFICATION COMPLETED")


if __name__ == "__main__":

    verify()
