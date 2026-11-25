from fastapi import APIRouter, Depends, Query

from app.auth import get_current_user
from app.database import get_db_connection

router = APIRouter(
    prefix="/api/v1/reports",
    tags=["Reports"],
)


@router.get("/low-stock")
def get_low_stock_report(
    location_id: int | None = Query(default=None, gt=0),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: dict = Depends(get_current_user),
):
    """Return paginated inventory items at or below their reorder point."""

    connection = get_db_connection()

    try:
        where_clause = """
            FROM inventory
            WHERE is_deleted = 0
              AND quantity <= reorder_point
        """

        filter_parameters = []

        if location_id is not None:
            where_clause += " AND location_id = ?"
            filter_parameters.append(location_id)

        total = connection.execute(
            f"SELECT COUNT(*) {where_clause}",
            filter_parameters,
        ).fetchone()[0]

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
                {where_clause}
                ORDER BY quantity ASC, name ASC, id ASC
                LIMIT ? OFFSET ?
            """,
            [*filter_parameters, limit, offset],
        ).fetchall()

        return {
            "total": total,
            "items": [dict(row) for row in rows],
        }

    finally:
        connection.close()