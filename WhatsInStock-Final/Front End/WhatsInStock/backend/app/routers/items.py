
import sqlite3
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.auth import get_current_user, require_roles
from app.database import get_db_connection
from app.item_schemas import (
    InventoryItemCreate,
    InventoryItemUpdate,
    StockAdjustment,
)

router = APIRouter(prefix="/api/v1/items", tags=["Items"])


def utc_timestamp() -> str:
    """Return an ISO 8601 UTC timestamp."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def fetch_item(connection, item_id: int, include_deleted: bool = False):
    """Fetch an inventory item, excluding deleted items by default."""
    query = "SELECT * FROM inventory WHERE id = ?"

    if not include_deleted:
        query += " AND is_deleted = 0"

    return connection.execute(query, (item_id,)).fetchone()


def validate_location(connection, location_id: int) -> None:
    """Raise 404 when the requested location does not exist."""
    location = connection.execute(
        "SELECT id FROM locations WHERE id = ?",
        (location_id,),
    ).fetchone()

    if location is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Location not found",
        )


def check_duplicate_sku(
    connection,
    sku: str,
    exclude_item_id: int | None = None,
) -> None:
    """Reject an SKU already assigned to another inventory item."""
    if exclude_item_id is None:
        existing = connection.execute(
            """
            SELECT id
            FROM inventory
            WHERE sku = ? COLLATE NOCASE
            """,
            (sku,),
        ).fetchone()
    else:
        existing = connection.execute(
            """
            SELECT id
            FROM inventory
            WHERE sku = ? COLLATE NOCASE
              AND id != ?
            """,
            (sku, exclude_item_id),
        ).fetchone()

    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An inventory item with this SKU already exists",
        )


# ---------------------------------------------------------
# LIST INVENTORY ITEMS
# ---------------------------------------------------------

@router.get("")
def get_items(
    location_id: int | None = Query(default=None, gt=0),
    below_reorder: bool = False,
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: dict = Depends(get_current_user),
):
    """Return filtered and paginated inventory items."""

    connection = get_db_connection()

    try:
        conditions = ["is_deleted = 0"]
        parameters = []

        if location_id is not None:
            conditions.append("location_id = ?")
            parameters.append(location_id)

        if below_reorder:
            conditions.append("quantity <= reorder_point")

        if search and search.strip():
            search_term = f"%{search.strip()}%"
            conditions.append("(sku LIKE ? OR name LIKE ?)")
            parameters.extend([search_term, search_term])

        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        total = connection.execute(
            f"""
            SELECT COUNT(*) AS total
            FROM inventory
            {where_clause}
            """,
            parameters,
        ).fetchone()["total"]

        rows = connection.execute(
            f"""
            SELECT
                id,
                sku,
                name,
                quantity,
                reorder_point,
                location_id,
                created_at,
                updated_at
            FROM inventory
            {where_clause}
            ORDER BY id
            LIMIT ? OFFSET ?
            """,
            parameters + [limit, offset],
        ).fetchall()

        return {
            "total": total,
            "items": [dict(row) for row in rows],
        }

    finally:
        connection.close()


# ---------------------------------------------------------
# CREATE INVENTORY ITEM
# ---------------------------------------------------------

@router.post("", status_code=status.HTTP_201_CREATED)
def create_item(
    item: InventoryItemCreate,
    user: dict = Depends(require_roles("manager", "admin")),
):
    """Create an inventory item using a user-entered SKU."""

    connection = get_db_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        check_duplicate_sku(connection, item.sku)
        validate_location(connection, item.location_id)

        timestamp = utc_timestamp()

        cursor = connection.execute(
            """
            INSERT INTO inventory (
                sku,
                name,
                quantity,
                reorder_point,
                location_id,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item.sku,
                item.name,
                item.quantity,
                item.reorder_point,
                item.location_id,
                timestamp,
                timestamp,
            ),
        )

        created_item = fetch_item(connection, cursor.lastrowid)

        connection.commit()

        return dict(created_item)

    except HTTPException:
        connection.rollback()
        raise

    except sqlite3.IntegrityError as error:
        connection.rollback()

        if "inventory.sku" in str(error):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An inventory item with this SKU already exists",
            ) from error

        if "inventory.location_id" in str(error):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Location not found",
            ) from error

        raise

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ---------------------------------------------------------
# UPDATE INVENTORY ITEM
# ---------------------------------------------------------

@router.patch("/{item_id}")
def update_item(
    item_id: int,
    item: InventoryItemUpdate,
    user: dict = Depends(require_roles("manager", "admin")),
):
    """Update editable inventory fields without changing quantity."""

    update_data = item.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one field must be provided for an update",
        )

    connection = get_db_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        existing_item = fetch_item(connection, item_id)

        if existing_item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory item not found",
            )

        if "sku" in update_data:
            check_duplicate_sku(
                connection,
                update_data["sku"],
                exclude_item_id=item_id,
            )

        if "location_id" in update_data:
            validate_location(connection, update_data["location_id"])

        allowed_columns = {
            "sku",
            "name",
            "reorder_point",
            "location_id",
        }

        columns = [
            column
            for column in update_data
            if column in allowed_columns
        ]

        if not columns:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="No valid fields were provided for an update",
            )

        assignments = [
            f"{column} = ?" for column in columns
        ]
        assignments.append("updated_at = ?")

        values = [update_data[column] for column in columns]
        values.append(utc_timestamp())
        values.append(item_id)

        connection.execute(
            f"""
            UPDATE inventory
            SET {", ".join(assignments)}
            WHERE id = ?
            """,
            values,
        )

        updated_item = fetch_item(connection, item_id)

        connection.commit()

        return dict(updated_item)

    except HTTPException:
        connection.rollback()
        raise

    except sqlite3.IntegrityError as error:
        connection.rollback()

        if "inventory.sku" in str(error):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An inventory item with this SKU already exists",
            ) from error

        if "inventory.location_id" in str(error):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Location not found",
            ) from error

        raise

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ---------------------------------------------------------
# DELETE INVENTORY ITEM
# ---------------------------------------------------------

@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_item(
    item_id: int,
    user: dict = Depends(require_roles("manager", "admin")),
):
    """Soft-delete an item while preserving its inventory and history."""

    connection = get_db_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        existing_item = fetch_item(connection, item_id)

        if existing_item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory item not found",
            )

        connection.execute(
            """
            UPDATE inventory
            SET is_deleted = 1,
                deleted_at = ?,
                deleted_by = ?
            WHERE id = ? AND is_deleted = 0
            """,
            (utc_timestamp(), user["username"], item_id),
        )

        connection.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    except HTTPException:
        connection.rollback()
        raise

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ---------------------------------------------------------
# LIST DELETED INVENTORY ITEMS
# ---------------------------------------------------------

@router.get("/deleted")
def get_deleted_items(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: dict = Depends(require_roles("manager", "admin")),
):
    """Return deleted inventory items for managers and administrators."""

    connection = get_db_connection()

    try:
        total = connection.execute(
            """
            SELECT COUNT(*) AS total
            FROM inventory
            WHERE is_deleted = 1
            """
        ).fetchone()["total"]

        rows = connection.execute(
            """
            SELECT
                id,
                sku,
                name,
                quantity,
                reorder_point,
                location_id,
                created_at,
                updated_at,
                deleted_at,
                deleted_by
            FROM inventory
            WHERE is_deleted = 1
            ORDER BY deleted_at DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        ).fetchall()

        return {
            "total": total,
            "items": [dict(row) for row in rows],
        }

    finally:
        connection.close()


# ---------------------------------------------------------
# RESTORE DELETED INVENTORY ITEM
# ---------------------------------------------------------

@router.post("/{item_id}/restore")
def restore_item(
    item_id: int,
    user: dict = Depends(require_roles("manager", "admin")),
):
    """Restore a deleted inventory item without changing its history."""

    connection = get_db_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        existing_item = fetch_item(
            connection,
            item_id,
            include_deleted=True,
        )

        if existing_item is None or existing_item["is_deleted"] != 1:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Deleted inventory item not found",
            )

        connection.execute(
            """
            UPDATE inventory
            SET is_deleted = 0,
                deleted_at = NULL,
                deleted_by = NULL,
                updated_at = ?
            WHERE id = ? AND is_deleted = 1
            """,
            (utc_timestamp(), item_id),
        )

        restored_item = fetch_item(connection, item_id)

        connection.commit()
        return dict(restored_item)

    except HTTPException:
        connection.rollback()
        raise

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ---------------------------------------------------------
# GET SINGLE INVENTORY ITEM
# ---------------------------------------------------------

@router.get("/{item_id}")
def get_item(
    item_id: int,
    user: dict = Depends(get_current_user),
):
    """Return one inventory item to authenticated users."""

    connection = get_db_connection()

    try:
        row = fetch_item(connection, item_id)

        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory item not found",
            )

        return dict(row)

    finally:
        connection.close()


# ---------------------------------------------------------
# ADJUST STOCK
# ---------------------------------------------------------

@router.post("/{item_id}/adjust")
def adjust_stock(
    item_id: int,
    adjustment: StockAdjustment,
    user: dict = Depends(get_current_user),
):
    """Adjust inventory and record the authenticated user."""

    if adjustment.delta == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Adjustment delta cannot be zero",
        )

    note = adjustment.note.strip() if adjustment.note else None

    connection = get_db_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        item = connection.execute(
            """
            SELECT id, quantity
            FROM inventory
            WHERE id = ? AND is_deleted = 0
            """,
            (item_id,),
        ).fetchone()

        if item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory item not found",
            )

        previous_quantity = item["quantity"]
        new_quantity = previous_quantity + adjustment.delta

        if new_quantity < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Adjustment would make stock negative",
            )

        timestamp = utc_timestamp()

        connection.execute(
            """
            UPDATE inventory
            SET quantity = ?, updated_at = ?
            WHERE id = ?
            """,
            (new_quantity, timestamp, item_id),
        )

        connection.execute(
            """
            INSERT INTO stock_history (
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
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item_id,
                adjustment.delta,
                previous_quantity,
                new_quantity,
                adjustment.reason,
                user["username"],
                user["id"],
                timestamp,
                note,
            ),
        )

        updated_item = fetch_item(connection, item_id)

        connection.commit()

        return dict(updated_item)

    except HTTPException:
        connection.rollback()
        raise

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ---------------------------------------------------------
# STOCK HISTORY
# ---------------------------------------------------------

@router.get("/{item_id}/history")
def get_stock_history(
    item_id: int,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: dict = Depends(get_current_user),
):
    """Return stock history, restricting deleted items to managers and admins."""

    connection = get_db_connection()

    try:
        item = connection.execute(
            """
            SELECT id, is_deleted
            FROM inventory
            WHERE id = ?
            """,
            (item_id,),
        ).fetchone()

        if item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory item not found",
            )

        if item["is_deleted"] == 1 and user["role"] not in ("manager", "admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to view deleted item history",
            )

        rows = connection.execute(
            """
            SELECT
                id,
                quantity_change AS delta,
                previous_quantity,
                reason,
                note,
                new_quantity AS quantity_after,
                changed_by AS username,
                user_id,
                created_at
            FROM stock_history
            WHERE inventory_id = ?
            ORDER BY created_at DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            (item_id, limit, offset),
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()