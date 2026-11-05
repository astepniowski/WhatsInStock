from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.auth import get_current_user, require_roles
from app.database import get_db_connection

router = APIRouter(prefix="/api/v1/locations", tags=["Locations"])


class LocationCreate(BaseModel):
    location_id: str = Field(..., min_length=1, max_length=50)
    location_name: str = Field(..., min_length=1, max_length=100)
    building: str = Field(..., min_length=1, max_length=100)
    floor: str = Field(..., min_length=1, max_length=50)
    description: str | None = Field(default=None, max_length=500)


class LocationUpdate(BaseModel):
    location_id: str | None = Field(default=None, min_length=1, max_length=50)
    location_name: str | None = Field(default=None, min_length=1, max_length=100)
    building: str | None = Field(default=None, min_length=1, max_length=100)
    floor: str | None = Field(default=None, min_length=1, max_length=50)
    description: str | None = Field(default=None, max_length=500)


def clean_text_fields(data: dict) -> dict:
    """Trim whitespace from supplied text fields and reject blank required values."""
    for field in ("location_id", "location_name", "building", "floor"):
        if field in data and data[field] is not None:
            data[field] = data[field].strip()
            if not data[field]:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"{field} cannot be blank",
                )

    if "description" in data and data["description"] is not None:
        data["description"] = data["description"].strip() or None

    return data


@router.get("")
def get_locations(user: dict = Depends(get_current_user)):
    """Return all locations to authenticated users."""
    connection = get_db_connection()
    try:
        rows = connection.execute(
            """
            SELECT id, location_id, location_name, building, floor, description
            FROM locations
            ORDER BY id
            """
        ).fetchall()

        return [
            {
                "id": row["id"],
                "location_id": row["location_id"],
                "location_name": row["location_name"],
                "name": row["location_name"],
                "building": row["building"],
                "floor": row["floor"],
                "description": row["description"],
            }
            for row in rows
        ]
    finally:
        connection.close()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_location(
    location: LocationCreate,
    user: dict = Depends(require_roles("manager", "admin")),
):
    """Create a location for managers and administrators."""
    data = clean_text_fields(location.model_dump())
    connection = get_db_connection()

    try:
        existing = connection.execute(
            "SELECT id FROM locations WHERE location_id = ?",
            (data["location_id"],),
        ).fetchone()

        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A location with this location ID already exists",
            )

        cursor = connection.execute(
            """
            INSERT INTO locations (
                location_id, location_name, building, floor, description
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                data["location_id"],
                data["location_name"],
                data["building"],
                data["floor"],
                data["description"],
            ),
        )
        connection.commit()

        row = connection.execute(
            """
            SELECT id, location_id, location_name, building, floor, description
            FROM locations WHERE id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()

        return {
            "message": "Location created successfully",
            "location": dict(row),
        }
    except HTTPException:
        connection.rollback()
        raise
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


@router.put("/{location_id}")
def update_location(
    location_id: int,
    location: LocationUpdate,
    user: dict = Depends(require_roles("manager", "admin")),
):
    """Update supplied fields for an existing location."""
    data = clean_text_fields(location.model_dump(exclude_unset=True))

    if not data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one field must be provided for an update",
        )

    connection = get_db_connection()
    try:
        existing = connection.execute(
            "SELECT id FROM locations WHERE id = ?",
            (location_id,),
        ).fetchone()

        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Location not found",
            )

        if "location_id" in data:
            duplicate = connection.execute(
                "SELECT id FROM locations WHERE location_id = ? AND id != ?",
                (data["location_id"], location_id),
            ).fetchone()

            if duplicate:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Another location already uses this location ID",
                )

        allowed_columns = {
            "location_id",
            "location_name",
            "building",
            "floor",
            "description",
        }
        columns = [column for column in data if column in allowed_columns]
        assignments = ", ".join(f"{column} = ?" for column in columns)
        values = [data[column] for column in columns] + [location_id]

        connection.execute(
            f"UPDATE locations SET {assignments} WHERE id = ?",
            values,
        )
        connection.commit()

        row = connection.execute(
            """
            SELECT id, location_id, location_name, building, floor, description
            FROM locations WHERE id = ?
            """,
            (location_id,),
        ).fetchone()

        return {
            "message": "Location updated successfully",
            "location": dict(row),
        }
    except HTTPException:
        connection.rollback()
        raise
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


@router.delete("/{location_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_location(
    location_id: int,
    user: dict = Depends(require_roles("manager", "admin")),
):
    """Delete a location only when no inventory items use its name."""
    connection = get_db_connection()
    try:
        location = connection.execute(
            "SELECT id, location_name FROM locations WHERE id = ?",
            (location_id,),
        ).fetchone()

        if location is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Location not found",
            )

        item_count = connection.execute(
            "SELECT COUNT(*) AS total FROM inventory WHERE location = ?",
            (location["location_name"],),
        ).fetchone()["total"]

        if item_count:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Cannot delete this location because {item_count} "
                    "inventory item(s) are assigned to it. Reassign them first."
                ),
            )

        connection.execute(
            "DELETE FROM locations WHERE id = ?",
            (location_id,),
        )
        connection.commit()
    except HTTPException:
        connection.rollback()
        raise
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    return None
