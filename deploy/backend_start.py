import os
import sys
import json

from pathlib import Path


STATE = Path("/state")

REQUIRED = [
    STATE / "data" / "embeddings" / "vectors.npy",
    STATE / "data" / "embeddings" / "metadata.json",
    STATE / "data" / "embeddings" / "index_config.json",
    STATE / "database" / "cdss.db",
    STATE / "database" / "security.db"
]


def main():

    if not (STATE / ".migration-complete").is_file():

        raise RuntimeError(
            "Persistent state has not been migrated. "
            "Complete the deployment migration first."
        )

    # Recover a previously interrupted index publication
    # before validating the active data folders.

    from backend.services.index_service import IndexManager

    manager = IndexManager(
        Path("/app"),
        workspace=STATE / "backups" / "document-management"
    )

    manager.recover()

    for path in REQUIRED:

        if not path.is_file():

            raise RuntimeError(
                f"Required persistent file missing: {path.name}"
            )

    if not list(
        (STATE / "data" / "raw").glob("*.pdf")
    ):

        raise RuntimeError(
            "No medical PDF documents are available"
        )

    config = json.loads(
        (
            STATE
            / "data"
            / "embeddings"
            / "index_config.json"
        ).read_text(encoding="utf-8-sig")
    )

    if not config.get("model"):

        raise RuntimeError(
            "Embedding model configuration missing"
        )

    if os.stat(
        STATE / "data"
    ).st_dev != os.stat(
        STATE / "backups"
    ).st_dev:

        raise RuntimeError(
            "Index and recovery workspace are "
            "on different filesystems"
        )

    from backend.security import accounts

    accounts.secret()

    accounts.initialize()

    if not any(
        user["active"]
        and user["role"] == "administrator"
        for user in accounts.list_users()
    ):

        raise RuntimeError(
            "No active administrator was migrated"
        )

    key = os.getenv("GROQ_API_KEY", "")

    if not key or key == "YOUR_ACTUAL_API_KEY":

        raise RuntimeError(
            "Groq runtime configuration is missing"
        )

    print("PERSISTENT STATE VERIFIED", flush=True)

    print("STARTING SECURED FASTAPI", flush=True)

    os.execv(
        sys.executable,
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.secure_app:app",
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
            "--workers",
            "1",
            "--no-access-log"
        ]
    )


if __name__ == "__main__":

    main()
