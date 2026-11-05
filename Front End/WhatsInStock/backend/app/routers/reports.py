from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.database import get_db_connection

router = APIRouter(prefix="/api/v1/reports", tags=["Reports"])


@router.get("/low-stock")
def get_low_stock_report(user: dict = Depends(get_current_user)):
    """Return inventory items at or below their reorder point."""
    connection = get_db_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                id,
                item_id,
                item_name,
                category,
                current_stock,
                minimum_stock,
                location
            FROM inventory
            WHERE current_stock <= minimum_stock
            ORDER BY current_stock ASC, item_name ASC
            """
        ).fetchall()

        return [
            {
                "id": row["id"],
                "sku": row["item_id"],
                "name": row["item_name"],
                "category": row["category"],
                "quantity": row["current_stock"],
                "reorder_point": row["minimum_stock"],
                "location": row["location"],
            }
            for row in rows
        ]
    finally:
        connection.close()
