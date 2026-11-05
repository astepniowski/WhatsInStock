
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.auth import get_current_user, require_roles
from app.database import get_db_connection

router = APIRouter(prefix="/api/v1/items", tags=["Items"])


# ---------------------------------------------------------
# ITEM ID GENERATION
# ---------------------------------------------------------

def initialize_item_id_sequence(connection):
    """
    Create and initialize the persistent Item ID sequence.

    Existing ITM-### identifiers are inspected only when the
    sequence table is first initialized.
    """

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS inventory_item_id_sequence (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            next_number INTEGER NOT NULL
        )
        """
    )

    existing = connection.execute(
        """
        SELECT next_number
        FROM inventory_item_id_sequence
        WHERE id = 1
        """
    ).fetchone()

    if existing is None:
        rows = connection.execute(
            """
            SELECT item_id
            FROM inventory
            """
        ).fetchall()

        highest = 0

        for row in rows:
            value = row["item_id"]

            if value.startswith("ITM-"):
                suffix = value[4:]

                if suffix.isdigit():
                    highest = max(highest, int(suffix))

        connection.execute(
            """
            INSERT INTO inventory_item_id_sequence (id, next_number)
            VALUES (1, ?)
            """,
            (highest + 1,),
        )

    return connection.execute(
        """
        SELECT next_number
        FROM inventory_item_id_sequence
        WHERE id = 1
        """
    ).fetchone()["next_number"]


def reserve_next_item_id(connection):
    """
    Reserve and advance the next Item ID.

    Call this inside a transaction to prevent concurrent
    requests from receiving the same identifier.
    """

    next_number = initialize_item_id_sequence(connection)

    connection.execute(
        """
        UPDATE inventory_item_id_sequence
        SET next_number = ?
        WHERE id = 1
        """,
        (next_number + 1,),
    )

    return f"ITM-{next_number:03d}"


@router.get("/next-id")
def get_next_item_id(
    user: dict = Depends(require_roles("manager", "admin")),
):
    """Preview the next automatically generated inventory ID."""

    connection = get_db_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        next_number = initialize_item_id_sequence(connection)

        connection.commit()

        return {
            "item_id": f"ITM-{next_number:03d}"
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ---------------------------------------------------------
# REQUEST MODELS
# ---------------------------------------------------------

class StockAdjustment(BaseModel):
    delta: int
    reason: Literal[
        "received",
        "sale",
        "damaged",
        "count_correction",
        "transfer",
    ]
    note: str | None = None


class InventoryItemCreate(BaseModel):
    item_name: str = Field(
        ...,
        min_length=1,
        max_length=150,
    )
    category: str = Field(
        ...,
        min_length=1,
        max_length=100,
    )
    current_stock: int = Field(
        ...,
        ge=0,
        description="Current quantity in stock",
    )
    minimum_stock: int = Field(
        ...,
        ge=0,
        description="Minimum desired stock quantity",
    )
    location: str = Field(
        ...,
        min_length=1,
        max_length=100,
    )


class InventoryItemUpdate(BaseModel):
    item_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
    )
    category: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )
    minimum_stock: int | None = Field(
        default=None,
        ge=0,
    )
    location: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )


# ---------------------------------------------------------
# INVENTORY LIST
# ---------------------------------------------------------

@router.get("")
def get_items(
    location_id: str | None = None,
    below_reorder: bool = False,
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: dict = Depends(get_current_user),
):
    """Return filtered and paginated inventory items."""

    connection = get_db_connection()

    try:
        conditions = []
        parameters = []

        if location_id:
            conditions.append("location = ?")
            parameters.append(location_id)

        if below_reorder:
            conditions.append("current_stock <= minimum_stock")

        if search and search.strip():
            search_term = f"%{search.strip()}%"

            conditions.append(
                "(item_id LIKE ? OR item_name LIKE ? OR category LIKE ?)"
            )

            parameters.extend(
                [search_term, search_term, search_term]
            )

        where_clause = ""

        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        total_row = connection.execute(
            f"SELECT COUNT(*) AS total FROM inventory {where_clause}",
            parameters,
        ).fetchone()

        total = total_row["total"]

        rows = connection.execute(
            f"""
            SELECT *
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
    """Create an inventory item with an automatically generated ID."""

    item_name = item.item_name.strip()
    category = item.category.strip()
    location = item.location.strip()

    if not item_name or not category or not location:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Item name, category, and location cannot be blank",
        )

    connection = get_db_connection()

    try:
        # Acquire a write lock before generating the ID.
        connection.execute("BEGIN IMMEDIATE")

        item_id = reserve_next_item_id(connection)

        cursor = connection.execute(
            """
            INSERT INTO inventory (
                item_id,
                item_name,
                category,
                current_stock,
                minimum_stock,
                location
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                item_id,
                item_name,
                category,
                item.current_stock,
                item.minimum_stock,
                location,
            ),
        )

        created_item = connection.execute(
            "SELECT * FROM inventory WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()

        connection.commit()

        return {
            "message": "Inventory item created successfully",
            "item": dict(created_item),
            "created_by": user["username"],
        }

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
    """Update only the inventory fields provided."""

    update_data = item.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one field must be provided for an update",
        )

    for field in ("item_name", "category", "location"):
        if field in update_data:
            value = update_data[field].strip()

            if not value:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"{field} cannot be blank",
                )

            update_data[field] = value

    connection = get_db_connection()

    try:
        existing_item = connection.execute(
            "SELECT id FROM inventory WHERE id = ?",
            (item_id,),
        ).fetchone()

        if existing_item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory item not found",
            )

        allowed_columns = {
            "item_name",
            "category",
            "minimum_stock",
            "location",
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

        assignments = ", ".join(
            f"{column} = ?" for column in columns
        )

        values = [update_data[column] for column in columns]
        values.append(item_id)

        connection.execute(
            f"UPDATE inventory SET {assignments} WHERE id = ?",
            values,
        )

        connection.commit()

        updated_item = connection.execute(
            "SELECT * FROM inventory WHERE id = ?",
            (item_id,),
        ).fetchone()

        return {
            "message": "Inventory item updated successfully",
            "item": dict(updated_item),
            "updated_by": user["username"],
        }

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
    """Delete an inventory item for managers and administrators."""

    connection = get_db_connection()

    try:
        existing_item = connection.execute(
            "SELECT id FROM inventory WHERE id = ?",
            (item_id,),
        ).fetchone()

        if existing_item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory item not found",
            )

        try:
            connection.execute(
                "DELETE FROM inventory WHERE id = ?",
                (item_id,),
            )

            connection.commit()

        except Exception as error:
            connection.rollback()

            if "FOREIGN KEY constraint failed" in str(error):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "This item cannot be deleted because it has stock "
                        "history. Preserve the historical records."
                    ),
                ) from error

            raise

        return None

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
        row = connection.execute(
            "SELECT * FROM inventory WHERE id = ?",
            (item_id,),
        ).fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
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
    """Adjust stock and record the authenticated user's identity."""

    if adjustment.delta == 0:
        raise HTTPException(
            status_code=400,
            detail="Adjustment delta cannot be zero",
        )

    reason = adjustment.reason.strip()

    if not reason:
        raise HTTPException(
            status_code=400,
            detail="Reason cannot be empty",
        )

    note = adjustment.note.strip() if adjustment.note else None

    connection = get_db_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        item = connection.execute(
            "SELECT id, current_stock FROM inventory WHERE id = ?",
            (item_id,),
        ).fetchone()

        if item is None:
            raise HTTPException(
                status_code=404,
                detail="Inventory item not found",
            )

        previous_quantity = item["current_stock"]
        new_quantity = previous_quantity + adjustment.delta

        if new_quantity < 0:
            raise HTTPException(
                status_code=400,
                detail="Adjustment would make stock negative",
            )

        connection.execute(
            """
            UPDATE inventory
            SET current_stock = ?
            WHERE id = ?
            """,
            (new_quantity, item_id),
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
                note
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item_id,
                adjustment.delta,
                previous_quantity,
                new_quantity,
                reason,
                user["username"],
                note,
            ),
        )

        connection.commit()

        return {
            "item_id": item_id,
            "previous_quantity": previous_quantity,
            "delta": adjustment.delta,
            "new_quantity": new_quantity,
            "reason": reason,
            "note": note,
            "changed_by": user["username"],
            "message": "Stock adjusted successfully",
        }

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
    """Return stock adjustment history to authenticated users."""

    connection = get_db_connection()

    try:
        item = connection.execute(
            "SELECT id FROM inventory WHERE id = ?",
            (item_id,),
        ).fetchone()

        if item is None:
            raise HTTPException(
                status_code=404,
                detail="Inventory item not found",
            )

        rows = connection.execute(
            """
            SELECT
                id,
                inventory_id,
                quantity_change AS delta,
                previous_quantity,
                new_quantity AS quantity_after,
                reason,
                changed_by AS user_id,
                created_at,
                note
            FROM stock_history
            WHERE inventory_id = ?
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (item_id, limit, offset),
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()
