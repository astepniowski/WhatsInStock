
import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from pwdlib import PasswordHash

from app.database import get_db_connection


SECRET_KEY = os.getenv("WHATSINSTOCK_SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError(
        "WHATSINSTOCK_SECRET_KEY environment variable is not configured."
    )

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 24 * 60

# Preserve verification of existing Argon2 accounts.
argon2_password_hash = PasswordHash.recommended()

# Use bcrypt for new password hashes.
bcrypt_password_hash = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
)

bearer_scheme = HTTPBearer()


def hash_password(password: str) -> str:
    """Hash new passwords using bcrypt."""
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Password exceeds bcrypt's 72-byte limit.")

    return bcrypt_password_hash.hash(password)


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify either a legacy Argon2 hash or a bcrypt hash."""
    if stored_hash.startswith("$argon2"):
        return argon2_password_hash.verify(password, stored_hash)

    if stored_hash.startswith(("$2a$", "$2b$", "$2y$")):
        return bcrypt_password_hash.verify(password, stored_hash)

    return False


def verify_password_and_update(
    password: str,
    stored_hash: str,
) -> tuple[bool, str | None]:
    """Verify a password and upgrade legacy Argon2 hashes when possible."""
    if not verify_password(password, stored_hash):
        return False, None

    if stored_hash.startswith("$argon2"):
        # Do not block a valid legacy login if the password exceeds
        # bcrypt's supported input length.
        if len(password.encode("utf-8")) <= 72:
            return True, hash_password(password)

    return True, None


def create_access_token(user: dict) -> str:
    """Create a signed JWT for an authenticated user."""
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user["id"]),
        "username": user["username"],
        "role": user["role"],
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
) -> dict:
    """Validate a bearer token and return its active database user."""

    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM],
        )
        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise credentials_error

    connection = get_db_connection()

    try:
        user = connection.execute(
            """
            SELECT id, username, role, is_active
            FROM users
            WHERE id = ?
            """,
            (user_id,),
        ).fetchone()

        if user is None or user["is_active"] != 1:
            raise credentials_error

        return dict(user)

    finally:
        connection.close()


def require_roles(*allowed_roles: str):
    """Require an authenticated user with an allowed role."""

    def role_checker(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )

        return user

    return role_checker
