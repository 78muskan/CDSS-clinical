import os
import secrets
import getpass

from pathlib import Path

from dotenv import dotenv_values

from backend.security import accounts


def main():

    root = Path(__file__).resolve().parents[2]

    env = root / ".env"

    current = dotenv_values(env) if env.exists() else {}

    existing = (
        os.getenv("CDSS_JWT_SECRET")
        or current.get("CDSS_JWT_SECRET")
    )

    if not existing:

        value = secrets.token_urlsafe(48)

        with env.open(
            "a",
            encoding="utf-8"
        ) as file:

            file.write(
                "\nCDSS_JWT_SECRET="
                + value
                + "\n"
            )

        print(
            "JWT signing key created locally."
        )

    elif len(existing.encode("utf-8")) < 32:

        raise RuntimeError(
            "Existing JWT secret is too short. "
            "Replace it securely before continuing."
        )

    else:

        print(
            "Existing JWT signing key preserved."
        )

    accounts.initialize()

    existing_admins = [
        user
        for user in accounts.list_users()
        if user["role"] == "administrator"
        and user["active"]
    ]

    if existing_admins:

        print(
            "An active administrator already exists."
        )

        return

    username = input(
        "Administrator username: "
    ).strip()

    password = getpass.getpass(
        "Administrator password (minimum 14 characters): "
    )

    confirmation = getpass.getpass(
        "Confirm administrator password: "
    )

    if password != confirmation:

        raise ValueError(
            "Passwords do not match"
        )

    user = accounts.create_user(
        username,
        password,
        "administrator"
    )

    print(
        "Administrator created:",
        user["username"]
    )

    print(
        "No plaintext password was stored."
    )


if __name__ == "__main__":

    main()
