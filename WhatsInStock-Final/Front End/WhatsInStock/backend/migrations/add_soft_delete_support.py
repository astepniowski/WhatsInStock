import argparse
import sqlite3
from pathlib import Path


def migrate_database(database_path: Path) -> None:
    database_path = database_path.resolve()

    expected_database = (
        Path(__file__).resolve().parents[2]
        / "data"
        / "whatsinstock_migration_test_v4.db"
    ).resolve()

    if database_path != expected_database:
        raise RuntimeError(
            "Safety check failed. This migration may only run against "
            f"{expected_database}"
        )

    if not database_path.is_file():
        raise FileNotFoundError(database_path)

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    try:
        tables = {
            row["name"]
            for row in connection.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
            """)
        }

        if not {"inventory", "stock_history"}.issubset(tables):
            raise RuntimeError("Required inventory tables are missing.")

        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(inventory)"
            )
        }

        if {"is_deleted", "deleted_at", "deleted_by"} & columns:
            raise RuntimeError(
                "Some soft-delete columns already exist. "
                "Migration was not applied."
            )

        original_inventory_count = connection.execute(
            "SELECT COUNT(*) FROM inventory"
        ).fetchone()[0]

        original_history_count = connection.execute(
            "SELECT COUNT(*) FROM stock_history"
        ).fetchone()[0]

        connection.execute("BEGIN IMMEDIATE")

        connection.execute("""
            ALTER TABLE inventory
            ADD COLUMN is_deleted INTEGER NOT NULL DEFAULT 0
            CHECK (is_deleted IN (0, 1))
        """)

        connection.execute("""
            ALTER TABLE inventory
            ADD COLUMN deleted_at TEXT
        """)

        connection.execute("""
            ALTER TABLE inventory
            ADD COLUMN deleted_by TEXT
        """)

        connection.execute("""
            CREATE INDEX idx_inventory_is_deleted
            ON inventory(is_deleted)
        """)

        migrated_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(inventory)"
            )
        }

        required_columns = {
            "is_deleted", "deleted_at", "deleted_by"
        }

        if not required_columns.issubset(migrated_columns):
            raise RuntimeError("Soft-delete columns were not created.")

        active_count = connection.execute("""
            SELECT COUNT(*)
            FROM inventory
            WHERE is_deleted = 0
        """).fetchone()[0]

        deleted_count = connection.execute("""
            SELECT COUNT(*)
            FROM inventory
            WHERE is_deleted = 1
        """).fetchone()[0]

        inventory_count = connection.execute(
            "SELECT COUNT(*) FROM inventory"
        ).fetchone()[0]

        history_count = connection.execute(
            "SELECT COUNT(*) FROM stock_history"
        ).fetchone()[0]

        if inventory_count != original_inventory_count:
            raise RuntimeError("Inventory record count changed.")

        if history_count != original_history_count:
            raise RuntimeError("Stock history count changed.")

        if active_count != original_inventory_count or deleted_count != 0:
            raise RuntimeError("Existing inventory was not preserved as active.")

        foreign_key_errors = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if foreign_key_errors:
            raise RuntimeError(
                f"Foreign key errors: {[dict(row) for row in foreign_key_errors]}"
            )

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if integrity != "ok":
            raise RuntimeError(f"Integrity check failed: {integrity}")

        connection.commit()

        print("SOFT-DELETE MIGRATION SUCCESSFUL")
        print("Database:", database_path)
        print("Inventory records preserved:", inventory_count)
        print("Stock history records preserved:", history_count)
        print("Active items:", active_count)
        print("Deleted items:", deleted_count)
        print("New columns:", ", ".join(sorted(required_columns)))
        print("Foreign key check: PASS")
        print("Integrity check:", integrity)

    except Exception:
        if connection.in_transaction:
            connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Add soft-delete support to WhatsInStock."
    )
    parser.add_argument(
        "--database",
        required=True,
        help="Explicit path to the SQLite database to migrate."
    )

    args = parser.parse_args()
    migrate_database(Path(args.database))
