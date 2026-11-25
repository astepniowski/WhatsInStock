
import argparse
import sqlite3
import sys
from pathlib import Path


EXPECTED_COLUMNS = [
    "id",
    "inventory_id",
    "quantity_change",
    "previous_quantity",
    "new_quantity",
    "reason",
    "changed_by",
    "user_id",
    "created_at",
    "note",
]

ALLOWED_REASONS = (
    "received",
    "sale",
    "damaged",
    "count_correction",
    "transfer",
)


def get_violations(connection):
    checks = {
        "zero quantity changes": """
            SELECT COUNT(*) FROM stock_history
            WHERE quantity_change = 0
        """,
        "negative previous quantities": """
            SELECT COUNT(*) FROM stock_history
            WHERE previous_quantity < 0
        """,
        "negative resulting quantities": """
            SELECT COUNT(*) FROM stock_history
            WHERE new_quantity < 0
        """,
        "incorrect quantity arithmetic": """
            SELECT COUNT(*) FROM stock_history
            WHERE new_quantity != previous_quantity + quantity_change
        """,
    }

    return {
        name: connection.execute(query).fetchone()[0]
        for name, query in checks.items()
    }


def migrate(database_path):
    database_path = Path(database_path).resolve()

    if not database_path.is_file():
        raise FileNotFoundError(
            f"Database does not exist: {database_path}"
        )

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    try:
        connection.execute("PRAGMA foreign_keys = ON")

        table = connection.execute("""
            SELECT sql
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'stock_history'
        """).fetchone()

        if table is None:
            raise RuntimeError("stock_history table does not exist.")

        columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(stock_history)"
            )
        ]

        if columns != EXPECTED_COLUMNS:
            raise RuntimeError(
                "Unexpected stock_history schema. "
                f"Found columns: {columns}"
            )

        if connection.execute("""
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'stock_history_new'
        """).fetchone():
            raise RuntimeError(
                "stock_history_new already exists. "
                "Inspect the database before proceeding."
            )

        original_sql = table["sql"].upper()

        if "CHECK" in original_sql:
            raise RuntimeError(
                "The table already contains CHECK constraints. "
                "This migration will not run twice."
            )

        violations = get_violations(connection)

        if any(violations.values()):
            raise RuntimeError(
                f"Existing history violates proposed constraints: "
                f"{violations}"
            )

        original_count = connection.execute(
            "SELECT COUNT(*) FROM stock_history"
        ).fetchone()[0]

        original_max_id = connection.execute(
            "SELECT COALESCE(MAX(id), 0) FROM stock_history"
        ).fetchone()[0]

        sequence_row = connection.execute("""
            SELECT seq
            FROM sqlite_sequence
            WHERE name = 'stock_history'
        """).fetchone()

        original_sequence = (
            sequence_row["seq"] if sequence_row else 0
        )

        print(f"Database: {database_path}")
        print(f"Existing history records: {original_count}")
        print("Pre-migration validation: passed")

        connection.execute("BEGIN IMMEDIATE")

        connection.execute("""
            CREATE TABLE stock_history_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                inventory_id INTEGER NOT NULL,
                quantity_change INTEGER NOT NULL
                    CHECK (quantity_change != 0),
                previous_quantity INTEGER NOT NULL
                    CHECK (previous_quantity >= 0),
                new_quantity INTEGER NOT NULL
                    CHECK (new_quantity >= 0),
                reason TEXT NOT NULL,
                changed_by TEXT,
                user_id INTEGER,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                note TEXT,
                CHECK (
                    new_quantity = previous_quantity + quantity_change
                )
            )
        """)

        connection.execute("""
            INSERT INTO stock_history_new (
                id,
                inventory_id,
                quantity_change,
                previous_quantity,
                new_quantity,
                reason,
                changed_by,
                user_id,
                created_at,
                note
            )
            SELECT
                id,
                inventory_id,
                quantity_change,
                previous_quantity,
                new_quantity,
                reason,
                changed_by,
                user_id,
                created_at,
                note
            FROM stock_history
        """)

        copied_count = connection.execute(
            "SELECT COUNT(*) FROM stock_history_new"
        ).fetchone()[0]

        if copied_count != original_count:
            raise RuntimeError(
                f"Record count mismatch: {original_count} vs {copied_count}"
            )

        differences = connection.execute("""
            SELECT COUNT(*)
            FROM (
                SELECT * FROM stock_history
                EXCEPT
                SELECT * FROM stock_history_new

                UNION ALL

                SELECT * FROM stock_history_new
                EXCEPT
                SELECT * FROM stock_history
            )
        """).fetchone()[0]

        if differences:
            raise RuntimeError(
                f"History data mismatch: {differences} differences"
            )

        connection.execute("DROP TABLE stock_history")
        connection.execute("""
            ALTER TABLE stock_history_new
            RENAME TO stock_history
        """)

        # Preserve the original AUTOINCREMENT high-water mark.
        new_sequence = max(original_sequence, original_max_id)

        connection.execute("""
            UPDATE sqlite_sequence
            SET seq = ?
            WHERE name = 'stock_history'
        """, (new_sequence,))

        if connection.execute("""
            SELECT changes()
        """).fetchone()[0] == 0:
            connection.execute("""
                INSERT INTO sqlite_sequence (name, seq)
                VALUES ('stock_history', ?)
            """, (new_sequence,))

        # Validate the rebuilt table before committing.
        final_count = connection.execute(
            "SELECT COUNT(*) FROM stock_history"
        ).fetchone()[0]

        if final_count != original_count:
            raise RuntimeError("Final record count validation failed.")

        final_violations = get_violations(connection)

        if any(final_violations.values()):
            raise RuntimeError(
                f"Post-migration validation failed: {final_violations}"
            )

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if integrity != "ok":
            raise RuntimeError(f"Integrity check failed: {integrity}")

        foreign_key_errors = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if foreign_key_errors:
            raise RuntimeError(
                f"Foreign key check failed: {foreign_key_errors}"
            )

        connection.commit()

        print("\nMigration completed successfully.")
        print(f"Preserved history records: {final_count}")
        print(f"Preserved AUTOINCREMENT sequence: {new_sequence}")
        print(f"Integrity check: {integrity}")
        print("Foreign key check: passed")
        print("Quantity constraint checks: passed")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(
        description="Add integrity constraints to stock_history."
    )

    parser.add_argument(
        "--database",
        required=True,
        help="Explicit path to the SQLite database to migrate.",
    )

    args = parser.parse_args()

    try:
        migrate(args.database)
    except Exception as error:
        print(f"\nMIGRATION FAILED: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
