import sqlite3
import logging

from typing import Literal

from fastapi import (
    APIRouter,
    HTTPException,
    Request,
    Query
)

from pydantic import BaseModel, Field

from backend.security import accounts

from backend.security.backup import (
    backup_databases
)


logger = logging.getLogger(__name__)

router = APIRouter()


class LoginRequest(BaseModel):

    username: str = Field(
        min_length=1,
        max_length=40
    )

    password: str = Field(
        min_length=1,
        max_length=128
    )


class UserRequest(BaseModel):

    username: str = Field(
        min_length=3,
        max_length=40
    )

    password: str = Field(
        min_length=14,
        max_length=128
    )

    role: Literal[
        "administrator",
        "researcher"
    ] = "researcher"


class AccountStatusRequest(BaseModel):

    active: bool


class BackupRequest(BaseModel):

    confirm: Literal[True]


def current_user(request):

    user = getattr(
        request.state,
        "security_user",
        None
    )

    if user is None:

        raise HTTPException(
            401,
            "Authentication required"
        )

    return user


def administrator(request):

    user = current_user(request)

    if user["role"] != "administrator":

        raise HTTPException(
            403,
            "Administrator permission required"
        )

    return user


@router.post(
    "/auth/login",
    tags=["Authentication"]
)
def login(payload: LoginRequest):

    try:

        user = accounts.verify_credentials(
            payload.username,
            payload.password
        )

    except accounts.AuthError:

        accounts.audit(
            "login_failed",
            route="/auth",
            status=401
        )

        raise HTTPException(
            401,
            "Invalid username or password"
        )

    result = accounts.issue_token(user)

    accounts.audit(
        "login_success",
        user_id=user["id"],
        route="/auth",
        status=200
    )

    return result


@router.get(
    "/auth/me",
    tags=["Authentication"]
)
def me(request: Request):

    user = current_user(request)

    return {
        key: user[key]
        for key in [
            "id",
            "username",
            "role",
            "active"
        ]
    }


@router.post(
    "/auth/logout",
    tags=["Authentication"]
)
def logout(request: Request):

    user = current_user(request)

    accounts.revoke_session(
        user["jti"]
    )

    accounts.audit(
        "logout",
        user_id=user["id"],
        route="/auth",
        status=200
    )

    return {
        "status": "logged_out"
    }


@router.get(
    "/auth/users",
    tags=["Administration"]
)
def users(request: Request):

    administrator(request)

    return accounts.list_users()


@router.post(
    "/auth/users",
    status_code=201,
    tags=["Administration"]
)
def create_user(
    payload: UserRequest,
    request: Request
):

    actor = administrator(request)

    try:

        user = accounts.create_user(
            payload.username,
            payload.password,
            payload.role
        )

    except ValueError as exc:

        raise HTTPException(
            400,
            str(exc)
        )

    accounts.audit(
        f"created_user:{user['id']}",
        user_id=actor["id"],
        route="/auth",
        status=201
    )

    return user


@router.patch(
    "/auth/users/{user_id}",
    tags=["Administration"]
)
def change_account_status(
    user_id: int,
    payload: AccountStatusRequest,
    request: Request
):

    actor = administrator(request)

    if actor["id"] == user_id:

        raise HTTPException(
            400,
            "Cannot deactivate or modify your own account"
        )

    with accounts.connection() as db:

        row = db.execute("""
            SELECT id, username, role, active
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

        if row is None:

            raise HTTPException(
                404,
                "User not found"
            )

        # Prevent removing an administrator account
        # through this API.
        if row["role"] == "administrator":

            raise HTTPException(
                400,
                "Administrator account changes "
                "require an offline maintenance procedure"
            )

        db.execute("""
            UPDATE users
            SET active = ?
            WHERE id = ?
        """, (
            int(payload.active),
            user_id
        ))

        if not payload.active:

            db.execute("""
                UPDATE sessions
                SET revoked = 1
                WHERE user_id = ?
            """, (user_id,))

    accounts.audit(
        f"account_status_changed:{user_id}",
        user_id=actor["id"],
        route="/auth",
        status=200
    )

    return {
        "id": user_id,
        "active": payload.active
    }


@router.get(
    "/security/audit",
    tags=["Administration"]
)
def audit_log(
    request: Request,
    limit: int = Query(
        default=100,
        ge=1,
        le=200
    )
):

    administrator(request)

    return accounts.read_audit(limit)


@router.post(
    "/security/backup",
    tags=["Administration"]
)
def backup(
    payload: BackupRequest,
    request: Request
):

    actor = administrator(request)

    try:

        result = backup_databases()

    except Exception as exc:

        logger.error(
            "Database backup failed: %s",
            type(exc).__name__
        )

        raise HTTPException(
            500,
            "Database backup failed"
        )

    accounts.audit(
        "database_backup_created",
        user_id=actor["id"],
        route="/security",
        status=200
    )

    return result


# Phase 2 - Doctor Registration


def validate_demo_doctor_password(password):

    if not 6 <= len(password) <= 128:
        raise HTTPException(
            400,
            "Password must contain 6-128 characters."
        )

    if not any(c.isdigit() for c in password):
        raise HTTPException(
            400,
            "Password must include at least one digit."
        )

    if not any(
        not c.isalnum() and not c.isspace()
        for c in password
    ):
        raise HTTPException(
            400,
            "Password must include at least one special symbol."
        )


class DoctorRegistrationRequest(BaseModel):

    username: str = Field(min_length=3, max_length=40)
    password: str = Field(min_length=6, max_length=128)
    confirm_password: str = Field(min_length=6, max_length=128)


@router.post(
    "/auth/register/doctor",
    status_code=201,
    tags=["Authentication"]
)
def register_doctor(payload: DoctorRegistrationRequest):

    validate_demo_doctor_password(payload.password)


    if payload.password != payload.confirm_password:
        raise HTTPException(
            400, "Passwords do not match"
        )

    try:
        username = accounts.validate_username(
            payload.username
        )

        hashed = accounts.PASSWORD_HASHER.hash(
            payload.password
        )

        with accounts.connection() as db:

            cursor = db.execute(
                """
                INSERT INTO users
                (username, password_hash, role, active, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    username,
                    hashed,
                    "doctor",
                    0,
                    accounts.timestamp()
                )
            )

            user_id = cursor.lastrowid

    except ValueError as exc:
        raise HTTPException(400, str(exc))

    except sqlite3.IntegrityError:
        raise HTTPException(
            409, "Unable to register this username"
        )

    accounts.audit(
        "doctor_registration",
        user_id=user_id,
        route="/auth",
        status=201
    )

    return {
        "username": username,
        "role": "doctor",
        "status": "pending_approval",
        "message": "Registration successful. Await administrator approval."
    }


class ResearcherRegistrationRequest(BaseModel):

    username: str = Field(min_length=3, max_length=40)
    password: str = Field(min_length=6, max_length=128)
    confirm_password: str = Field(min_length=6, max_length=128)


@router.post(
    "/auth/register/researcher",
    status_code=201,
    tags=["Authentication"]
)
def register_researcher(payload: ResearcherRegistrationRequest):

    validate_demo_doctor_password(payload.password)


    if payload.password != payload.confirm_password:
        raise HTTPException(
            400, "Passwords do not match"
        )

    try:
        username = accounts.validate_username(
            payload.username
        )

        hashed = accounts.PASSWORD_HASHER.hash(
            payload.password
        )

        with accounts.connection() as db:

            cursor = db.execute(
                """
                INSERT INTO users
                (username, password_hash, role, active, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    username,
                    hashed,
                    "researcher",
                    0,
                    accounts.timestamp()
                )
            )

            user_id = cursor.lastrowid

    except ValueError as exc:
        raise HTTPException(400, str(exc))

    except sqlite3.IntegrityError:
        raise HTTPException(
            409, "Unable to register this username"
        )

    accounts.audit(
        "researcher_registration",
        user_id=user_id,
        route="/auth",
        status=201
    )

    return {
        "username": username,
        "role": "researcher",
        "status": "pending_approval",
        "message": "Registration successful. Await administrator approval."
    }

