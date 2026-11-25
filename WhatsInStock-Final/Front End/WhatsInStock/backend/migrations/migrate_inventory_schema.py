import argparse
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def migrate_database(database_path: Path) -> None:
    database_path = database_path.resolve()

    if not database_path.is_file():
        raise FileNotFoundError(database_path)

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    try:
        connection.execute("PRAGMA foreign_keys = OFF")

        tables = {
            row["name"]
            for row in connection.execute("""
                SELECT name FROM sqlite_master
                WHERE type = 'table'
            """)
        }

        required = {
            "inventory",
            "locations",
            "stock_history",
            "users",
            "inventory_item_id_sequence",
        }

        missing = required - tables
        if missing:
            raise RuntimeError(f"Missing required tables: {missing}")

        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(inventory)"
            )
        }

        if "sku" in columns:
            raise RuntimeError("Database already appears to be migrated.")

        expected_old = {
            "id", "item_id", "item_name", "category",
            "current_stock", "minimum_stock", "location"
        }

        if not expected_old.issubset(columns):
            raise RuntimeError(
                f"Unexpected inventory schema. Found: {columns}"
            )

        original_counts = {}
        for table in required:
            original_counts[table] = connection.execute(
                f'SELECT COUNT(*) FROM "{table}"'
            ).fetchone()[0]

        locations = connection.execute("""
            SELECT id, location_name
            FROM locations
        """).fetchall()

        location_map = {
            row["location_name"].strip().casefold(): row["id"]
            for row in locations
        }

        inventory = connection.execute("""
            SELECT id, item_id, item_name, category,
                   current_stock, minimum_stock, location
            FROM inventory
            ORDER BY id
        """).fetchall()

        mapped_items = []
        migration_timestamp = datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S")

        seen_skus = set()

        for item in inventory:
            sku = item["item_id"].strip()

            if not sku:
                raise RuntimeError(
                    f"Inventory record {item['id']} has an empty SKU."
                )

            if sku.casefold() in seen_skus:
                raise RuntimeError(f"Duplicate SKU: {sku}")

            seen_skus.add(sku.casefold())

            location_key = item["location"].strip().casefold()
            location_id = location_map.get(location_key)

            if location_id is None:
                raise RuntimeError(
                    f"Cannot map location for inventory record "
                    f"{item['id']}: {item['location']}"
                )

            if item["current_stock"] < 0:
                raise RuntimeError(
                    f"Negative stock on inventory record {item['id']}."
                )

            if item["minimum_stock"] < 0:
                raise RuntimeError(
                    f"Negative reorder point on inventory record {item['id']}."
                )

            mapped_items.append((
                item["id"],
                sku,
                item["item_name"],
                item["current_stock"],
                item["minimum_stock"],
                location_id,
                migration_timestamp,
                migration_timestamp,
                item["category"],
            ))

        connection.execute("BEGIN IMMEDIATE")

        connection.execute("""
            CREATE TABLE inventory_legacy_category (
                inventory_id INTEGER PRIMARY KEY,
                category TEXT NOT NULL,
                FOREIGN KEY (inventory_id)
                    REFERENCES inventory(id)
                    ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE TABLE inventory_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sku TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK (quantity >= 0),
                reorder_point INTEGER NOT NULL CHECK (reorder_point >= 0),
                location_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (location_id)
                    REFERENCES locations(id)
                    ON DELETE RESTRICT
            )
        """)

        connection.executemany("""
            INSERT INTO inventory_new (
                id, sku, name, quantity, reorder_point,
                location_id, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, [item[:8] for item in mapped_items])

        connection.executemany("""
            INSERT INTO inventory_legacy_category (
                inventory_id, category
            )
            VALUES (?, ?)
        """, [
            (item[0], item[8])
            for item in mapped_items
        ])

        connection.execute("DROP TABLE inventory")
        connection.execute(
            "ALTER TABLE inventory_new RENAME TO inventory"
        )

                # Rebuild stock_history without an inventory foreign key.
        # This preserves audit records when an inventory item is deleted.
        # Existing usernames are retained in changed_by and mapped to user_id
        # wherever a matching account exists.

        connection.execute("""
            CREATE TABLE stock_history_new (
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
                history.id,
                history.inventory_id,
                history.quantity_change,
                history.previous_quantity,
                history.new_quantity,
                history.reason,
                history.changed_by,
                users.id,
                history.created_at,
                history.note
            FROM stock_history AS history
            LEFT JOIN users
                ON users.username = history.changed_by COLLATE NOCASE
        """)

        connection.execute("DROP TABLE stock_history")

        connection.execute(
            "ALTER TABLE stock_history_new RENAME TO stock_history"
        )

        new_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(inventory)"
            )
        }

        expected_new = {
            "id", "sku", "name", "quantity",
            "reorder_point", "location_id",
            "created_at", "updated_at"
        }

        if new_columns != expected_new:
            raise RuntimeError(
                f"Unexpected migrated schema: {new_columns}"
            )

        for table, original_count in original_counts.items():
            current_count = connection.execute(
                f'SELECT COUNT(*) FROM "{table}"'
            ).fetchone()[0]

            if current_count != original_count:
                raise RuntimeError(
                    f"Record count changed in {table}: "
                    f"{original_count} -> {current_count}"
                )

        category_count = connection.execute("""
            SELECT COUNT(*) FROM inventory_legacy_category
        """).fetchone()[0]

        if category_count != original_counts["inventory"]:
            raise RuntimeError("Legacy category preservation failed.")

        foreign_key_errors = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if foreign_key_errors:
            raise RuntimeError(
                f"Foreign key errors: {[dict(r) for r in foreign_key_errors]}"
            )

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if integrity != "ok":
            raise RuntimeError(f"Integrity check failed: {integrity}")

        # Commit only after all migration validations pass.
        connection.commit()
        connection.execute("PRAGMA foreign_keys = ON")

        print("MIGRATION SUCCESSFUL")
        print("Database:", database_path)
        print("Migration timestamp (UTC):", migration_timestamp)
        print("Inventory records:", original_counts["inventory"])
        print("Locations preserved:", original_counts["locations"])
        print("Users preserved:", original_counts["users"])
        print("Stock history preserved:", original_counts["stock_history"])
        print("Legacy categories preserved:", category_count)
        print("Automatic ID sequence retained as legacy data.")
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
        description="Migrate WhatsInStock inventory to API Spec v1.1."
    )
    parser.add_argument(
        "--database",
        required=True,
        help="Explicit path to the SQLite database to migrate."
    )

    args = parser.parse_args()
    migrate_database(Path(args.database))
