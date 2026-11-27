import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[2]

DB_PATH = ROOT / "database" / "evaluation.db"


def now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def connection():

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    db = sqlite3.connect(
        DB_PATH,
        timeout=30
    )

    db.row_factory = sqlite3.Row

    try:

        db.execute("""
            CREATE TABLE IF NOT EXISTS annotations (
                question_id TEXT NOT NULL,
                dataset_hash TEXT NOT NULL,
                index_hash TEXT NOT NULL,
                payload TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (
                    question_id,
                    dataset_hash,
                    index_hash
                )
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS evaluation_runs (
                id TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                created_at TEXT NOT NULL,
                payload TEXT NOT NULL
            )
        """)

        yield db

        db.commit()

    except Exception:

        db.rollback()
        raise

    finally:

        db.close()


def save_annotation(
    question_id,
    dataset_hash,
    index_hash,
    payload
):

    with connection() as db:

        db.execute("""
            INSERT INTO annotations (
                question_id,
                dataset_hash,
                index_hash,
                payload,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT (
                question_id,
                dataset_hash,
                index_hash
            )
            DO UPDATE SET
                payload = excluded.payload,
                updated_at = excluded.updated_at
        """, (
            question_id,
            dataset_hash,
            index_hash,
            json.dumps(payload, ensure_ascii=False),
            now()
        ))


def get_annotations(dataset_hash, index_hash):

    with connection() as db:

        rows = db.execute("""
            SELECT question_id, payload, updated_at
            FROM annotations
            WHERE dataset_hash = ? AND index_hash = ?
        """, (
            dataset_hash,
            index_hash
        )).fetchall()

    return {
        row["question_id"]: {
            **json.loads(row["payload"]),
            "updated_at": row["updated_at"]
        }
        for row in rows
    }


def save_run(kind, payload):

    record = {
        "id": uuid4().hex,
        "kind": kind,
        "created_at": now(),
        "data": payload
    }

    with connection() as db:

        db.execute("""
            INSERT INTO evaluation_runs (
                id, kind, created_at, payload
            )
            VALUES (?, ?, ?, ?)
        """, (
            record["id"],
            kind,
            record["created_at"],
            json.dumps(payload, ensure_ascii=False, allow_nan=False)
        ))

    return record


def get_run(run_id):

    with connection() as db:

        row = db.execute("""
            SELECT *
            FROM evaluation_runs
            WHERE id = ?
        """, (run_id,)).fetchone()

    if row is None:
        raise KeyError("Evaluation record not found")

    return {
        "id": row["id"],
        "kind": row["kind"],
        "created_at": row["created_at"],
        "data": json.loads(row["payload"])
    }


def list_runs(limit=50):

    with connection() as db:

        rows = db.execute("""
            SELECT id, kind, created_at
            FROM evaluation_runs
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return [dict(row) for row in rows]
