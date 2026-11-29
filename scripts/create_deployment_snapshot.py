import json
import shutil
import sqlite3
import hashlib

from pathlib import Path
from datetime import datetime
from contextlib import closing


ROOT = Path(__file__).resolve().parent.parent

BACKUP_ROOT = (
    ROOT.parent
    / f"{ROOT.name}-backups"
)

STAMP = datetime.now().strftime(
    "%Y%m%d-%H%M%S-%f"
)

SNAPSHOT = BACKUP_ROOT / f"docker-migration-{STAMP}"

INDEX_FILES = [
    "vectors.npy",
    "metadata.json",
    "index_config.json"
]


def file_hash(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest()


def copy_database(source, destination):

    with closing(
        sqlite3.connect(
            source.resolve().as_uri() + "?mode=ro",
            uri=True,
            timeout=30
        )
    ) as original:

        with closing(
            sqlite3.connect(destination)
        ) as target:

            original.backup(target)

            check = target.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            if check != "ok":

                raise RuntimeError(
                    f"Invalid database snapshot: {source.name}"
                )

            target.commit()


def main():

    journal = (
        BACKUP_ROOT
        / "document-management"
        / "transaction.json"
    )

    if journal.exists():

        raise RuntimeError(
            "An unfinished document-index transaction exists. "
            "Recover the Windows application before migration."
        )

    SNAPSHOT.mkdir(
        parents=True,
        exist_ok=False
    )

    data = SNAPSHOT / "data"

    databases = SNAPSHOT / "database"

    data.mkdir()

    databases.mkdir()

    for folder in [
        "raw",
        "processed",
        "chunks",
        "embeddings"
    ]:

        source = ROOT / "data" / folder

        if not source.is_dir():

            raise RuntimeError(
                f"Missing medical data folder: {folder}"
            )

        shutil.copytree(
            source,
            data / folder
        )

    database_names = []

    for name in [
        "cdss.db",
        "evaluation.db",
        "security.db"
    ]:

        source = ROOT / "database" / name

        if not source.is_file():

            if name == "evaluation.db":

                continue

            raise RuntimeError(
                f"Required database missing: {name}"
            )

        copy_database(
            source,
            databases / name
        )

        database_names.append(name)

    # Require new logins after migration.
    # Do not modify the original Windows security database.

    with closing(
        sqlite3.connect(
            databases / "security.db"
        )
    ) as security:

        security.execute(
            "UPDATE sessions SET revoked = 1"
        )

        security.commit()

    manifest = {
        "medical_pdfs": len(
            list(
                (data / "raw").glob("*.pdf")
            )
        ),

        "databases": database_names,

        "index_hashes": {
            name: file_hash(
                data / "embeddings" / name
            )
            for name in INDEX_FILES
        }
    }

    if manifest["medical_pdfs"] == 0:

        raise RuntimeError(
            "Snapshot contains no medical PDFs"
        )

    (SNAPSHOT / "manifest.json").write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )

    print(SNAPSHOT)


if __name__ == "__main__":

    main()
