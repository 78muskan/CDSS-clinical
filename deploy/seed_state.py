import os
import json
import shutil
import sqlite3
import hashlib

from pathlib import Path
from contextlib import closing


STATE = Path("/state")

SOURCE = Path("/seed")

MARKER = STATE / ".migration-complete"

STAGING = STATE / ".migration-staging"

APP_UID = 10001

APP_GID = 10001


def file_hash(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest()


def verify_snapshot(root, manifest):

    for filename, expected in (
        manifest["index_hashes"].items()
    ):

        path = (
            root
            / "data"
            / "embeddings"
            / filename
        )

        if file_hash(path) != expected:

            raise RuntimeError(
                f"Index checksum mismatch: {filename}"
            )

    pdf_count = len(
        list(
            (
                root
                / "data"
                / "raw"
            ).glob("*.pdf")
        )
    )

    if pdf_count != manifest["medical_pdfs"]:

        raise RuntimeError(
            "Medical document count mismatch"
        )

    for name in manifest["databases"]:

        path = root / "database" / name

        with closing(
            sqlite3.connect(
                path.resolve().as_uri() + "?mode=ro",
                uri=True
            )
        ) as db:

            check = db.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            if check != "ok":

                raise RuntimeError(
                    f"Database integrity failed: {name}"
                )


def permissions(root):

    for directory, subdirs, files in os.walk(root):

        directory = Path(directory)

        os.chown(
            directory,
            APP_UID,
            APP_GID
        )

        os.chmod(
            directory,
            0o700
        )

        for name in files:

            path = directory / name

            os.chown(
                path,
                APP_UID,
                APP_GID
            )

            os.chmod(
                path,
                0o600
            )


def main():

    if MARKER.exists():

        raise RuntimeError(
            "Docker state is already initialized. "
            "Existing data will not be overwritten."
        )

    if STAGING.exists():

        raise RuntimeError(
            "Interrupted migration detected. "
            "Inspect the existing state before retrying."
        )

    for name in [
        "data",
        "database",
        "backups",
        "model-cache"
    ]:

        path = STATE / name

        if path.exists() and any(path.iterdir()):

            raise RuntimeError(
                f"Persistent folder is not empty: {name}"
            )

    manifest = json.loads(
        (SOURCE / "manifest.json").read_text(
            encoding="utf-8"
        )
    )

    STAGING.mkdir()

    for name in [
        "data",
        "database"
    ]:

        shutil.copytree(
            SOURCE / name,
            STAGING / name
        )

    verify_snapshot(
        STAGING,
        manifest
    )

    for name in [
        "data",
        "database"
    ]:

        target = STATE / name

        if target.exists():

            target.rmdir()

        (STAGING / name).rename(target)

    STAGING.rmdir()

    for name in [
        "backups",
        "model-cache"
    ]:

        (STATE / name).mkdir(
            exist_ok=True
        )

    verify_snapshot(
        STATE,
        manifest
    )

    MARKER.write_text(
        json.dumps(
            manifest,
            indent=2
        ),
        encoding="utf-8"
    )

    permissions(STATE)

    print("PERSISTENT STATE MIGRATION SUCCESSFUL")

    print(
        "Medical PDFs:",
        manifest["medical_pdfs"]
    )

    print(
        "Databases:",
        ", ".join(manifest["databases"])
    )

    print("Index checksums verified")

    print("SQLite integrity verified")


if __name__ == "__main__":

    main()
