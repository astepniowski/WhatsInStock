
import os
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Allow tests to use a separate SQLite database without changing production data.
DATABASE_PATH = Path(
    os.environ.get(
        "WHATSINSTOCK_DATABASE_PATH",
        str(PROJECT_ROOT / "data" / "whatsinstock.db"),
    )
).resolve()


def get_db_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    """Create additional tables required by the API if they do not exist."""
    connection = get_db_connection()

    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS stock_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                inventory_id INTEGER NOT NULL,
                quantity_change INTEGER NOT NULL,
                previous_quantity INTEGER NOT NULL,
                new_quantity INTEGER NOT NULL,
                reason TEXT NOT NULL,
                changed_by TEXT,
                user_id INTEGER,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                note TEXT
            )
            """
        )

        # Add missing columns to existing databases without rebuilding tables.
        history_columns = {
            column["name"]
            for column in connection.execute(
                "PRAGMA table_info(stock_history)"
            ).fetchall()
        }

        if "note" not in history_columns:
            connection.execute(
                "ALTER TABLE stock_history ADD COLUMN note TEXT"
            )

        if "user_id" not in history_columns:
            connection.execute(
                "ALTER TABLE stock_history ADD COLUMN user_id INTEGER"
            )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL
                    CHECK (role IN ('staff', 'manager', 'admin')),
                is_active INTEGER NOT NULL DEFAULT 1
                    CHECK (is_active IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        connection.commit()

    finally:
        connection.close()
