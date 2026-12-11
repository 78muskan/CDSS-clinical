import json
import sqlite3

from contextlib import contextmanager

from backend.config import DATABASE_PATH


@contextmanager
def connection():
    """Open and safely close a database connection."""

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    conn = sqlite3.connect(
        DATABASE_PATH,
        timeout=10
    )

    conn.row_factory = sqlite3.Row

    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Initialize persistent clinical query storage."""

    with connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS queries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                sources_json TEXT NOT NULL,
                model TEXT,
                status TEXT NOT NULL,
                latency REAL,
                retrieval_latency REAL,
                generation_latency REAL,
                feedback TEXT,
                created_at TEXT DEFAULT (
                    strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                )
            )
        """)

        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(queries)"
            )
        }


        # RBAC ownership migration

        if "owner_user_id" not in columns:

            conn.execute("""
                ALTER TABLE queries
                ADD COLUMN owner_user_id INTEGER
            """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_queries_owner_user_id
            ON queries(owner_user_id)
        """)

        required = {
            "id", "question", "answer", "sources_json",
            "model", "status", "latency",
            "retrieval_latency", "generation_latency",
            "feedback", "created_at"
        }

        if not required.issubset(columns):
            raise RuntimeError(
                "Existing database requires a reviewed migration"
            )

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_queries_created
            ON queries(created_at)
        """)


def decode_row(row) -> dict:
    """Convert stored JSON evidence into a Python list."""

    record = dict(row)

    record["sources"] = json.loads(
        record.pop("sources_json")
    )

    return record


def save_query(
    result: dict,
    owner_user_id: int | None = None
) -> int:
    """Store a generated answer and its evidence."""

    with connection() as conn:

        cursor = conn.execute("""
            INSERT INTO queries (
                question,
                answer,
                sources_json,
                model,
                status,
                latency,
                retrieval_latency,
                generation_latency,
                owner_user_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            result["question"],
            result["answer"],
            json.dumps(
                result["sources"],
                ensure_ascii=False
            ),
            result.get("model"),
            result["status"],
            result.get("latency"),
            result.get("retrieval_latency"),
            result.get("generation_latency"),
            owner_user_id
        ))

        return int(cursor.lastrowid)


def get_history(
    search: str = "",
    limit: int = 50,
    offset: int = 0
) -> list[dict]:
    """Retrieve recent or matching queries."""

    with connection() as conn:

        rows = conn.execute("""
            SELECT *
            FROM queries
            WHERE question LIKE ?
               OR answer LIKE ?
            ORDER BY id DESC
            LIMIT ? OFFSET ?
        """, (
            f"%{search}%",
            f"%{search}%",
            limit,
            offset
        )).fetchall()

        return [decode_row(row) for row in rows]


def get_query(query_id: int) -> dict | None:
    with connection() as conn:

        row = conn.execute("""
            SELECT *
            FROM queries
            WHERE id = ?
        """, (query_id,)).fetchone()

        return decode_row(row) if row else None


def delete_query(query_id: int) -> bool:
    with connection() as conn:

        cursor = conn.execute("""
            DELETE FROM queries
            WHERE id = ?
        """, (query_id,))

        return cursor.rowcount > 0


def clear_history() -> int:
    with connection() as conn:

        cursor = conn.execute(
            "DELETE FROM queries"
        )

        return cursor.rowcount


def save_feedback(
    query_id: int,
    feedback: str
) -> bool:

    with connection() as conn:

        cursor = conn.execute("""
            UPDATE queries
            SET feedback = ?
            WHERE id = ?
        """, (
            feedback,
            query_id
        ))

        return cursor.rowcount > 0


def get_query_statistics() -> dict:
    """Calculate statistics from actual stored queries."""

    with connection() as conn:

        row = conn.execute("""
            SELECT
                COUNT(*) AS total_queries,

                COUNT(
                    CASE WHEN status = 'generated'
                    THEN 1 END
                ) AS generated_answers,

                COUNT(
                    CASE WHEN status = 'insufficient_evidence'
                    THEN 1 END
                ) AS insufficient_evidence,

                AVG(latency) AS average_latency,

                AVG(retrieval_latency)
                    AS average_retrieval_latency,

                AVG(generation_latency)
                    AS average_generation_latency,

                COUNT(
                    CASE WHEN feedback = 'helpful'
                    THEN 1 END
                ) AS helpful,

                COUNT(
                    CASE WHEN feedback = 'not_helpful'
                    THEN 1 END
                ) AS not_helpful

            FROM queries
        """).fetchone()

        return dict(row)


# RBAC-02D: Doctor-specific clinical history.

def get_owned_history(
    owner_user_id: int,
    search: str = "",
    limit: int = 50,
    offset: int = 0
) -> list[dict]:

    with connection() as conn:

        rows = conn.execute("""
            SELECT *
            FROM queries
            WHERE owner_user_id = ?
              AND (
                  question LIKE ?
                  OR answer LIKE ?
              )
            ORDER BY id DESC
            LIMIT ? OFFSET ?
        """, (
            owner_user_id,
            f"%{search}%",
            f"%{search}%",
            limit,
            offset
        )).fetchall()

        return [
            decode_row(row)
            for row in rows
        ]


def get_owned_query(
    query_id: int,
    owner_user_id: int
) -> dict | None:

    with connection() as conn:

        row = conn.execute("""
            SELECT *
            FROM queries
            WHERE id = ?
              AND owner_user_id = ?
        """, (
            query_id,
            owner_user_id
        )).fetchone()

        return decode_row(row) if row else None



def save_owned_feedback(
    query_id: int,
    owner_user_id: int,
    feedback: str
) -> bool:

    if feedback not in {"helpful", "not_helpful"}:
        raise ValueError("Invalid feedback value")

    with connection() as conn:

        cursor = conn.execute("""
            UPDATE queries
            SET feedback = ?
            WHERE id = ?
              AND owner_user_id = ?
        """, (
            feedback,
            query_id,
            owner_user_id
        ))

        return cursor.rowcount > 0
