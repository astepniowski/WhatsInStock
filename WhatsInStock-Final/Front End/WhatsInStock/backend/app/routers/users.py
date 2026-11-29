from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.auth import (
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)
from app.database import get_db_connection


router = APIRouter(prefix="/api/v1/users", tags=["User Management"])


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8)
    role: str = Field(default="staff")


class UserUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=50)
    role: str | None = None


class UserStatusUpdate(BaseModel):
    is_active: bool


class PasswordChange(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8)


class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    is_active: bool
    created_at: str


class UserProfileResponse(BaseModel):
    id: int
    username: str
    role: str
    is_active: bool
    created_at: str


def get_active_admin_count(connection):
    result = connection.execute(
        """
        SELECT COUNT(*) AS total
        FROM users
        WHERE role = 'admin' AND is_active = 1
        """
    ).fetchone()

    return result["total"]


@router.get("", response_model=list[UserResponse])
def list_users(admin: dict = Depends(require_roles("admin"))):
    connection = get_db_connection()

    try:
        users = connection.execute(
            """
            SELECT id, username, role, is_active, created_at
            FROM users
            ORDER BY username COLLATE NOCASE
            """
        ).fetchall()

        return [
            {
                "id": user["id"],
                "username": user["username"],
                "role": user["role"],
                "is_active": bool(user["is_active"]),
                "created_at": user["created_at"],
            }
            for user in users
        ]

    finally:
        connection.close()


@router.get("/me", response_model=UserProfileResponse)
def get_own_profile(user: dict = Depends(get_current_user)):
    connection = get_db_connection()

    try:
        account = connection.execute(
            """
            SELECT id, username, role, is_active, created_at
            FROM users
            WHERE id = ?
            """,
            (user["id"],),
        ).fetchone()

        if account is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        return {
            "id": account["id"],
            "username": account["username"],
            "role": account["role"],
            "is_active": bool(account["is_active"]),
            "created_at": account["created_at"],
        }

    finally:
        connection.close()


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user_data: UserCreate,
    admin: dict = Depends(require_roles("admin")),
):
    if user_data.role not in ("staff", "manager", "admin"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role",
        )

    connection = get_db_connection()

    try:
        existing_user = connection.execute(
            "SELECT id FROM users WHERE username = ?",
            (user_data.username,),
        ).fetchone()

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username already exists",
            )

        cursor = connection.execute(
            """
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, ?)
            """,
            (
                user_data.username,
                hash_password(user_data.password),
                user_data.role,
            ),
        )

        connection.commit()

        user = connection.execute(
            """
            SELECT id, username, role, is_active, created_at
            FROM users
            WHERE id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()

        return {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"],
            "is_active": bool(user["is_active"]),
            "created_at": user["created_at"],
        }

    finally:
        connection.close()


@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    user_data: UserUpdate,
    admin: dict = Depends(require_roles("admin")),
):
    if user_data.username is None and user_data.role is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided",
        )

    if user_data.role is not None and user_data.role not in (
        "staff",
        "manager",
        "admin",
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role",
        )

    connection = get_db_connection()

    try:
        target = connection.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()

        if target is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        if (
            target["role"] == "admin"
            and target["is_active"] == 1
            and user_data.role is not None
            and user_data.role != "admin"
            and get_active_admin_count(connection) <= 1
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot demote the last active administrator",
            )

        new_username = user_data.username or target["username"]
        new_role = user_data.role or target["role"]

        try:
            connection.execute(
                """
                UPDATE users
                SET username = ?, role = ?
                WHERE id = ?
                """,
                (new_username, new_role, user_id),
            )
            connection.commit()

        except Exception as error:
            if "UNIQUE constraint failed" in str(error):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Username already exists",
                )
            raise

        updated = connection.execute(
            """
            SELECT id, username, role, is_active, created_at
            FROM users
            WHERE id = ?
            """,
            (user_id,),
        ).fetchone()

        return {
            "id": updated["id"],
            "username": updated["username"],
            "role": updated["role"],
            "is_active": bool(updated["is_active"]),
            "created_at": updated["created_at"],
        }

    finally:
        connection.close()


@router.patch("/{user_id}/status", response_model=UserResponse)
def update_user_status(
    user_id: int,
    status_data: UserStatusUpdate,
    admin: dict = Depends(require_roles("admin")),
):
    connection = get_db_connection()

    try:
        target = connection.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()

        if target is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        if user_id == admin["id"] and not status_data.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot deactivate your own account",
            )

        if (
            target["role"] == "admin"
            and target["is_active"] == 1
            and not status_data.is_active
            and get_active_admin_count(connection) <= 1
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot deactivate the last active administrator",
            )

        connection.execute(
            "UPDATE users SET is_active = ? WHERE id = ?",
            (int(status_data.is_active), user_id),
        )
        connection.commit()

        updated = connection.execute(
            """
            SELECT id, username, role, is_active, created_at
            FROM users
            WHERE id = ?
            """,
            (user_id,),
        ).fetchone()

        return {
            "id": updated["id"],
            "username": updated["username"],
            "role": updated["role"],
            "is_active": bool(updated["is_active"]),
            "created_at": updated["created_at"],
        }

    finally:
        connection.close()


@router.put("/me/password")
def change_own_password(
    password_data: PasswordChange,
    user: dict = Depends(get_current_user),
):
    connection = get_db_connection()

    try:
        account = connection.execute(
            "SELECT password_hash FROM users WHERE id = ?",
            (user["id"],),
        ).fetchone()

        if account is None or not verify_password(
            password_data.current_password,
            account["password_hash"],
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect",
            )

        connection.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (hash_password(password_data.new_password), user["id"]),
        )

        connection.commit()

        return {"message": "Password updated successfully"}

    finally:
        connection.close()