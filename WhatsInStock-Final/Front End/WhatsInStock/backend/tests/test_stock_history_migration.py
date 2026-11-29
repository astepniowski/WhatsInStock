
import sqlite3
from pathlib import Path

import pytest

from migrations.add_stock_history_constraints import migrate


def create_legacy_database(database_path):
    """Create a disposable database with the original history schema."""

    connection = sqlite3.connect(database_path)

    connection.execute("""
        CREATE TABLE stock_history (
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
    """)

    connection.execute("""
        INSERT INTO stock_history (
            id, inventory_id, quantity_change,
            previous_quantity, new_quantity,
            reason, changed_by, user_id, note
        )
        VALUES
            (1, 10, 5, 5, 10, 'received',
             'test_user', 1, 'Valid record'),
            (2, 999, -2, 10, 8, 'Testing stock adjustment',
             'legacy_user', NULL, 'Orphaned historical record')
    """)

    # Advance the AUTOINCREMENT sequence beyond the largest existing ID.
    connection.execute("""
        INSERT INTO stock_history (
            id, inventory_id, quantity_change,
            previous_quantity, new_quantity, reason
        )
        VALUES (50, 10, 1, 8, 9, 'received')
    """)

    connection.execute("""
        DELETE FROM stock_history WHERE id = 50
    """)

    connection.commit()
    connection.close()


def read_history(database_path):
    connection = sqlite3.connect(database_path)

    try:
        return connection.execute("""
            SELECT *
            FROM stock_history
            ORDER BY id
        """).fetchall()
    finally:
        connection.close()


def get_sequence(database_path):
    connection = sqlite3.connect(database_path)

    try:
        row = connection.execute("""
            SELECT seq
            FROM sqlite_sequence
            WHERE name = 'stock_history'
        """).fetchone()

        return row[0] if row else None
    finally:
        connection.close()


def test_migration_preserves_all_history_records(tmp_path):
    database_path = tmp_path / "migration_test.db"
    create_legacy_database(database_path)

    original_rows = read_history(database_path)

    migrate(database_path)

    migrated_rows = read_history(database_path)

    assert migrated_rows == original_rows
    assert len(migrated_rows) == 2


def test_migration_preserves_legacy_reasons_and_orphaned_records(tmp_path):
    database_path = tmp_path / "migration_test.db"
    create_legacy_database(database_path)

    original_rows = read_history(database_path)

    migrate(database_path)

    migrated_rows = read_history(database_path)

    assert migrated_rows == original_rows
    assert migrated_rows[1][1] == 999
    assert migrated_rows[1][5] == "Testing stock adjustment"


def test_migration_preserves_autoincrement_sequence(tmp_path):
    database_path = tmp_path / "migration_test.db"
    create_legacy_database(database_path)

    assert get_sequence(database_path) == 50

    migrate(database_path)

    assert get_sequence(database_path) == 50


def test_migrated_database_rejects_invalid_history(tmp_path):
    database_path = tmp_path / "migration_test.db"
    create_legacy_database(database_path)

    migrate(database_path)

    connection = sqlite3.connect(database_path)

    invalid_records = [
        (10, 0, 5, 5, "received"),
        (10, 1, -1, 0, "received"),
        (10, -6, 5, -1, "received"),
        (10, 1, 5, 7, "received"),
    ]

    try:
        for record in invalid_records:
            with pytest.raises(sqlite3.IntegrityError):
                connection.execute("""
                    INSERT INTO stock_history (
                        inventory_id,
                        quantity_change,
                        previous_quantity,
                        new_quantity,
                        reason
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, record)

            connection.rollback()

        count = connection.execute(
            "SELECT COUNT(*) FROM stock_history"
        ).fetchone()[0]

        assert count == 2

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        assert integrity == "ok"

    finally:
        connection.close()


def test_migration_refuses_to_run_twice(tmp_path):
    database_path = tmp_path / "migration_test.db"
    create_legacy_database(database_path)

    migrate(database_path)

    original_rows = read_history(database_path)

    with pytest.raises(RuntimeError, match="already contains CHECK"):
        migrate(database_path)

    assert read_history(database_path) == original_rows


def test_migration_refuses_existing_invalid_history(tmp_path):
    database_path = tmp_path / "migration_test.db"
    create_legacy_database(database_path)

    connection = sqlite3.connect(database_path)

    connection.execute("""
        INSERT INTO stock_history (
            inventory_id,
            quantity_change,
            previous_quantity,
            new_quantity,
            reason
        )
        VALUES (10, 0, 5, 5, 'received')
    """)

    connection.commit()
    connection.close()

    original_rows = read_history(database_path)

    with pytest.raises(RuntimeError, match="violates proposed constraints"):
        migrate(database_path)

    assert read_history(database_path) == original_rows
