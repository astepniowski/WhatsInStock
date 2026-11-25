import sqlite3
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth import get_current_user, require_roles
from app.database import get_db_connection

router = APIRouter(
    prefix="/api/v1/locations",
    tags=["Locations"],
)


class LocationInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    building: str = Field(min_length=1, max_length=100)
    floor: str = Field(min_length=1, max_length=30)
    description: str = Field(default="", max_length=500)


def clean_location(location: LocationInput) -> dict:
    values = {
        "name": location.name.strip(),
        "building": location.building.strip(),
        "floor": location.floor.strip(),
        "description": location.description.strip(),
    }

    for field in ("name", "building", "floor"):
        if not values[field]:
            raise HTTPException(
                status_code=422,
                detail=f"{field} cannot be blank.",
            )

    return values


def location_response(row) -> dict:
    """Return location details without the legacy text identifier."""

    return {
        "id": row["id"],
        "name": row["name"],
        "building": row["building"],
        "floor": row["floor"],
        "description": row["description"],
    }


@router.get("")
def get_locations(user: dict = Depends(get_current_user)):
    connection = get_db_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                id,
                location_name AS name,
                building,
                floor,
                description
            FROM locations
            ORDER BY id
            """
        ).fetchall()

        return [location_response(row) for row in rows]

    finally:
        connection.close()


@router.post("", status_code=201)
def create_location(
    location: LocationInput,
    admin: dict = Depends(require_roles("manager", "admin")),
):
    values = clean_location(location)
    connection = get_db_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO locations (
                location_id,
                location_name,
                building,
                floor,
                description
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                f"legacy-{uuid.uuid4().hex}",
                values["name"],
                values["building"],
                values["floor"],
                values["description"],
            ),
        )

        connection.commit()

        row = connection.execute(
            """
            SELECT
                id,
                location_name AS name,
                building,
                floor,
                description
            FROM locations
            WHERE id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()

        return location_response(row)

    except sqlite3.IntegrityError:
        connection.rollback()
        raise HTTPException(
            status_code=409,
            detail="Unable to create this location.",
        )

    finally:
        connection.close()


@router.put("/{location_id}")
def update_location(
    location_id: int,
    location: LocationInput,
    admin: dict = Depends(require_roles("manager", "admin")),
):
    values = clean_location(location)
    connection = get_db_connection()

    try:
        existing = connection.execute(
            "SELECT id FROM locations WHERE id = ?",
            (location_id,),
        ).fetchone()

        if existing is None:
            raise HTTPException(
                status_code=404,
                detail="Location not found.",
            )

        connection.execute(
            """
            UPDATE locations
            SET
                location_name = ?,
                building = ?,
                floor = ?,
                description = ?
            WHERE id = ?
            """,
            (
                values["name"],
                values["building"],
                values["floor"],
                values["description"],
                location_id,
            ),
        )

        connection.commit()

        row = connection.execute(
            """
            SELECT
                id,
                location_name AS name,
                building,
                floor,
                description
            FROM locations
            WHERE id = ?
            """,
            (location_id,),
        ).fetchone()

        return location_response(row)

    finally:
        connection.close()


@router.delete("/{location_id}")
def delete_location(
    location_id: int,
    admin: dict = Depends(require_roles("manager", "admin")),
):
    connection = get_db_connection()

    try:
        existing = connection.execute(
            "SELECT id FROM locations WHERE id = ?",
            (location_id,),
        ).fetchone()

        if existing is None:
            raise HTTPException(
                status_code=404,
                detail="Location not found.",
            )

        usage = connection.execute(
            """
            SELECT COUNT(*)
            FROM inventory
            WHERE location_id = ?
            """,
            (location_id,),
        ).fetchone()[0]

        if usage > 0:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"This location cannot be deleted because "
                    f"{usage} inventory record(s) reference it."
                ),
            )

        connection.execute(
            "DELETE FROM locations WHERE id = ?",
            (location_id,),
        )

        connection.commit()

        return {
            "message": "Location deleted successfully.",
            "id": location_id,
        }

    finally:
        connection.close()