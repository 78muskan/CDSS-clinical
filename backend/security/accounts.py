import os
import re
import time
import sqlite3

from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4

import jwt

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env")

DB_PATH = ROOT / "database" / "security.db"

ISSUER = "clinical-ai-cdss"
AUDIENCE = "clinical-ai-api"

TOKEN_LIFETIME = 3600

PASSWORD_HASHER = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=2,
    hash_len=32,
    salt_len=16
)

DUMMY_HASH = PASSWORD_HASHER.hash(
    uuid4().hex
)

ROLES = {"administrator", "researcher"}


class AuthError(Exception):
    pass


def timestamp():

    return datetime.now(
        timezone.utc
    ).isoformat()


def secret():

    value = os.getenv(
        "CDSS_JWT_SECRET", ""
    )

    if len(value.encode("utf-8")) < 32:

        raise RuntimeError(
            "CDSS_JWT_SECRET must contain "
            "at least 32 bytes"
        )

    return value


@contextmanager
def connection():

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    db = sqlite3.connect(
        DB_PATH,
        timeout=10
    )

    db.row_factory = sqlite3.Row

    db.execute(
        "PRAGMA foreign_keys = ON"
    )

    try:

        with db:

            yield db

    finally:

        db.close()


def initialize():

    with connection() as db:

        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(
                    role IN ('administrator', 'researcher')
                ),
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                jti TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                revoked INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE INDEX IF NOT EXISTS idx_sessions_expiry
            ON sessions(expires_at);

            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                user_id INTEGER,
                event TEXT NOT NULL,
                route TEXT NOT NULL,
                status INTEGER
            );
        """)


def validate_username(username):

    username = username.strip().lower()

    if not re.fullmatch(
        r"[a-z0-9_.-]{3,40}",
        username
    ):

        raise ValueError(
            "Username must contain 3-40 letters, "
            "numbers, dots, hyphens or underscores"
        )

    return username


def validate_password(password):

    if not 14 <= len(password) <= 128:

        raise ValueError(
            "Password must contain 14-128 characters"
        )


def public_user(row):

    return {
        "id": row["id"],
        "username": row["username"],
        "role": row["role"],
        "active": bool(row["active"])
    }


def create_user(username, password, role):

    username = validate_username(username)

    validate_password(password)

    if role not in ROLES:

        raise ValueError("Invalid user role")

    hashed = PASSWORD_HASHER.hash(password)

    try:

        with connection() as db:

            cursor = db.execute("""
                INSERT INTO users (
                    username,
                    password_hash,
                    role,
                    created_at
                )
                VALUES (?, ?, ?, ?)
            """, (
                username,
                hashed,
                role,
                timestamp()
            ))

            row = db.execute("""
                SELECT *
                FROM users
                WHERE id = ?
            """, (
                cursor.lastrowid,
            )).fetchone()

            return public_user(row)

    except sqlite3.IntegrityError as exc:

        raise ValueError(
            "Username is already registered"
        ) from exc


def list_users():

    with connection() as db:

        rows = db.execute("""
            SELECT id, username, role, active
            FROM users
            ORDER BY id
        """).fetchall()

    return [
        public_user(row)
        for row in rows
    ]


def verify_credentials(username, password):

    username = username.strip().lower()

    with connection() as db:

        row = db.execute("""
            SELECT *
            FROM users
            WHERE username = ?
        """, (username,)).fetchone()

    hashed = (
        row["password_hash"]
        if row is not None
        else DUMMY_HASH
    )

    try:

        valid = PASSWORD_HASHER.verify(
            hashed,
            password
        )

    except VerificationError:

        valid = False

    if (
        not valid
        or row is None
        or not row["active"]
    ):

        raise AuthError(
            "Invalid username or password"
        )

    if PASSWORD_HASHER.check_needs_rehash(hashed):

        updated = PASSWORD_HASHER.hash(password)

        with connection() as db:

            db.execute("""
                UPDATE users
                SET password_hash = ?
                WHERE id = ?
                  AND password_hash = ?
            """, (
                updated,
                row["id"],
                hashed
            ))

    return public_user(row)


def issue_token(user):

    signing_key = secret()

    now = int(time.time())

    claims = {
        "sub": str(user["id"]),
        "jti": uuid4().hex,
        "iat": now,
        "exp": now + TOKEN_LIFETIME,
        "iss": ISSUER,
        "aud": AUDIENCE
    }

    token = jwt.encode(
        claims,
        signing_key,
        algorithm="HS256"
    )

    with connection() as db:

        db.execute("""
            DELETE FROM sessions
            WHERE expires_at <= ?
        """, (now,))

        db.execute("""
            INSERT INTO sessions (
                jti,
                user_id,
                expires_at
            )
            VALUES (?, ?, ?)
        """, (
            claims["jti"],
            user["id"],
            claims["exp"]
        ))

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": TOKEN_LIFETIME,
        "user": user
    }


def authenticate_token(token):

    if not token or len(token) > 4096:

        raise AuthError(
            "Invalid or expired session"
        )

    try:

        claims = jwt.decode(
            token,
            secret(),
            algorithms=["HS256"],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={
                "require": [
                    "sub", "jti", "exp",
                    "iat", "iss", "aud"
                ]
            }
        )

        user_id = int(claims["sub"])

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError
    ) as exc:

        raise AuthError(
            "Invalid or expired session"
        ) from exc

    with connection() as db:

        row = db.execute("""
            SELECT users.*
            FROM users
            JOIN sessions
              ON sessions.user_id = users.id
            WHERE users.id = ?
              AND sessions.jti = ?
              AND sessions.revoked = 0
              AND sessions.expires_at > ?
              AND users.active = 1
        """, (
            user_id,
            claims["jti"],
            int(time.time())
        )).fetchone()

    if row is None:

        raise AuthError(
            "Invalid or expired session"
        )

    return {
        **public_user(row),
        "jti": claims["jti"]
    }


def revoke_session(jti):

    with connection() as db:

        db.execute("""
            UPDATE sessions
            SET revoked = 1
            WHERE jti = ?
        """, (jti,))


def audit(event, user_id=None, route="", status=None):

    with connection() as db:

        db.execute("""
            INSERT INTO audit_events (
                created_at,
                user_id,
                event,
                route,
                status
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            timestamp(),
            user_id,
            event,
            route,
            status
        ))


def read_audit(limit=100):

    limit = max(
        1,
        min(int(limit), 200)
    )

    with connection() as db:

        rows = db.execute("""
            SELECT
                id,
                created_at,
                user_id,
                event,
                route,
                status
            FROM audit_events
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return [dict(row) for row in rows]
