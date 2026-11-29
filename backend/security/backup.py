import sqlite3
import shutil

from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from backend import db as clinical_db
from backend.evaluation import store
from backend.security import accounts


ROOT = Path(__file__).resolve().parents[2]

BACKUP_DIR = ROOT.parent / "CDSS-clinical-backups"


def backup_databases():

    stamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d-%H%M%S")

    backup_id = (
        f"database-{stamp}-{uuid4().hex[:8]}"
    )

    destination = BACKUP_DIR / backup_id

    destination.mkdir(
        parents=True,
        exist_ok=False
    )

    sources = {
        "cdss.db": clinical_db.DATABASE_PATH,
        "evaluation.db": store.DB_PATH,
        "security.db": accounts.DB_PATH
    }

    completed = []
    unavailable = []

    try:

        for name, source in sources.items():

            source = Path(source)

            if not source.is_file():

                unavailable.append(name)

                continue

            target = destination / name

            with sqlite3.connect(
                source.resolve().as_uri() + "?mode=ro",
                uri=True,
                timeout=30
            ) as original:

                with sqlite3.connect(target) as copy:

                    original.backup(copy)

                    result = copy.execute(
                        "PRAGMA integrity_check"
                    ).fetchone()[0]

                    if result != "ok":

                        raise RuntimeError(
                            "Database backup integrity check failed"
                        )

            completed.append({
                "database": name,
                "size_bytes": target.stat().st_size,
                "integrity_check": "ok"
            })

        if not completed:

            raise RuntimeError(
                "No databases available for backup"
            )

    except Exception:

        shutil.rmtree(
            destination,
            ignore_errors=True
        )

        raise

    return {
        "backup_id": backup_id,
        "created_at": stamp,
        "files": completed,
        "unavailable": unavailable
    }
