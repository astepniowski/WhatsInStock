from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.auth import (
    create_access_token,
    get_current_user,
    verify_password,
)
from app.database import get_db_connection

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class UserResponse(BaseModel):
    id: int
    username: str
    role: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 86400


@router.post("/login", response_model=LoginResponse)
def login(credentials: LoginRequest):
    """Authenticate a user using JSON credentials."""

    connection = get_db_connection()

    try:
        user = connection.execute(
            """
            SELECT id, username, password_hash, role, is_active
            FROM users
            WHERE username = ?
            """,
            (credentials.username,),
        ).fetchone()

        if (
            user is None
            or user["is_active"] != 1
            or not verify_password(
                credentials.password,
                user["password_hash"],
            )
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        token = create_access_token(dict(user))

        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": 86400,
        }

    finally:
        connection.close()


@router.get("/me", response_model=UserResponse)
def get_me(user: dict = Depends(get_current_user)):
    """Return the authenticated user's public information."""

    return {
        "id": user["id"],
        "username": user["username"],
        "role": user["role"],
    }