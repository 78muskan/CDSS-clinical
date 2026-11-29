import sqlite3

from pathlib import Path
from contextlib import closing
from datetime import datetime


ROOT = Path(__file__).resolve().parent.parent

DATABASES = ROOT / "database"

BACKUPS = (
    ROOT.parent
    / "CDSS-clinical-backups"
    / (
        "before-db-optimization-"
        + datetime.now().strftime(
            "%Y%m%d-%H%M%S-%f"
        )
    )
)


INDEXES = {

    "cdss.db": [],

    "evaluation.db": [
        """
        CREATE INDEX IF NOT EXISTS
        idx_evaluation_runs_created
        ON evaluation_runs(created_at DESC)
        """,

        """
        CREATE INDEX IF NOT EXISTS
        idx_annotation_versions
        ON annotations(dataset_hash, index_hash)
        """
    ],

    "security.db": [
        """
        CREATE INDEX IF NOT EXISTS
        idx_security_sessions_user
        ON sessions(user_id)
        """
    ]
}


def optimize():

    BACKUPS.mkdir(
        parents=True,
        exist_ok=False
    )

    for name, statements in INDEXES.items():

        path = DATABASES / name

        if not path.is_file():

            print("SKIPPED: Missing", name)

            continue

        with closing(
            sqlite3.connect(
                path,
                timeout=30
            )
        ) as connection:

            check = connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            if check != "ok":

                raise RuntimeError(
                    f"Integrity check failed: {name}"
                )

            with closing(
                sqlite3.connect(BACKUPS / name)
            ) as backup:

                connection.backup(backup)

                assert backup.execute(
                    "PRAGMA integrity_check"
                ).fetchone()[0] == "ok"

            mode = connection.execute(
                "PRAGMA journal_mode=WAL"
            ).fetchone()[0]

            if mode.lower() != "wal":

                raise RuntimeError(
                    f"WAL could not be enabled: {name}"
                )

            with connection:

                for statement in statements:

                    connection.execute(statement)

                connection.execute(
                    "PRAGMA optimize"
                )

            assert connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0] == "ok"

            print(
                "OPTIMIZED:",
                name,
                "| journal:",
                mode,
                "| integrity: ok"
            )

    print("Backups:", BACKUPS)


if __name__ == "__main__":

    optimize()
