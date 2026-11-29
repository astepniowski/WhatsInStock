import os
import shutil
import sqlite3
import uuid
from pathlib import Path

import pytest


# ============================================================
# TEST DATABASE CONFIGURATION
# ============================================================

BACKEND_DIR = Path(__file__).resolve().parents[1]

BASELINE_DB = (
    BACKEND_DIR
    / "test_data"
    / "whatsinstock_test.db"
)


# ============================================================
# DATABASE FIXTURES
# ============================================================

@pytest.fixture(scope="session")
def test_database(tmp_path_factory):
    """
    Create a temporary database for the test session.

    The original baseline database is never modified.
    """

    if not BASELINE_DB.exists():
        raise FileNotFoundError(
            f"Baseline test database not found: {BASELINE_DB}"
        )

    test_dir = tmp_path_factory.mktemp(
        "whatsinstock_tests"
    )

    database_path = test_dir / "test_database.db"

    shutil.copy2(BASELINE_DB, database_path)

    # Configure environment variables before importing
    # the FastAPI application or authentication modules.
    os.environ["WHATSINSTOCK_DATABASE_PATH"] = str(
        database_path
    )

    os.environ["WHATSINSTOCK_SECRET_KEY"] = (
        "pytest-only-secret-key-not-for-production"
    )

    return database_path


@pytest.fixture(autouse=True)
def reset_test_database(test_database):
    """
    Restore the baseline database before every test.

    This prevents one test from affecting another.
    """

    shutil.copy2(BASELINE_DB, test_database)


# ============================================================
# FASTAPI TEST CLIENT
# ============================================================

@pytest.fixture
def client(test_database):
    """
    Provide a FastAPI TestClient.

    The application is imported only after the test
    database and secret key have been configured.
    """

    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


# ============================================================
# AUTHENTICATION TEST USERS
# ============================================================

@pytest.fixture
def auth_users(client, test_database):
    """
    Create temporary active and inactive staff accounts.

    These accounts exist only in the isolated test database.
    """

    from app.auth import hash_password

    suffix = uuid.uuid4().hex[:8]

    active_username = f"pytest_staff_{suffix}"
    inactive_username = f"pytest_inactive_{suffix}"

    active_password = "TestPassword123!"
    inactive_password = "InactivePassword123!"

    connection = sqlite3.connect(test_database)

    try:
        # Create an active staff account.
        active_cursor = connection.execute(
            """
            INSERT INTO users (
                username,
                password_hash,
                role,
                is_active
            )
            VALUES (?, ?, 'staff', 1)
            """,
            (
                active_username,
                hash_password(active_password),
            ),
        )

        # Create an inactive staff account.
        inactive_cursor = connection.execute(
            """
            INSERT INTO users (
                username,
                password_hash,
                role,
                is_active
            )
            VALUES (?, ?, 'staff', 0)
            """,
            (
                inactive_username,
                hash_password(inactive_password),
            ),
        )

        connection.commit()

        return {
            "active": {
                "id": active_cursor.lastrowid,
                "username": active_username,
                "password": active_password,
            },
            "inactive": {
                "id": inactive_cursor.lastrowid,
                "username": inactive_username,
                "password": inactive_password,
            },
        }

    finally:
        connection.close()

@pytest.fixture
def role_users(client, test_database):
    """Create temporary accounts for all three application roles."""

    from app.auth import hash_password

    suffix = uuid.uuid4().hex[:8]

    users = {
        "staff": {
            "username": f"pytest_staff_{suffix}",
            "password": "StaffPassword123!",
            "role": "staff",
        },
        "manager": {
            "username": f"pytest_manager_{suffix}",
            "password": "ManagerPassword123!",
            "role": "manager",
        },
        "admin": {
            "username": f"pytest_admin_{suffix}",
            "password": "AdminPassword123!",
            "role": "admin",
        },
    }

    connection = sqlite3.connect(test_database)

    try:
        for user in users.values():
            cursor = connection.execute(
                """
                INSERT INTO users (
                    username,
                    password_hash,
                    role,
                    is_active
                )
                VALUES (?, ?, ?, 1)
                """,
                (
                    user["username"],
                    hash_password(user["password"]),
                    user["role"],
                ),
            )

            user["id"] = cursor.lastrowid

        connection.commit()

        return users

    finally:
        connection.close()