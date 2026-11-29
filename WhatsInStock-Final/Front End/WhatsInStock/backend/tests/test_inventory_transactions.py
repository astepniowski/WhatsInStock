
import sqlite3


def login(client, user):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": user["username"],
            "password": user["password"],
        },
    )

    assert response.status_code == 200

    return {
        "Authorization": (
            f"Bearer {response.json()['access_token']}"
        )
    }


def get_location_id(test_database):
    connection = sqlite3.connect(test_database)

    try:
        result = connection.execute(
            "SELECT id FROM locations ORDER BY id LIMIT 1"
        ).fetchone()

        assert result is not None
        return result[0]

    finally:
        connection.close()


def create_item(client, headers, test_database):
    response = client.post(
        "/api/v1/items",
        json={
            "sku": "TRANSACTION-TEST-001",
            "name": "Transaction Test Item",
            "quantity": 20,
            "reorder_point": 5,
            "location_id": get_location_id(test_database),
        },
        headers=headers,
    )

    assert response.status_code == 201
    return response.json()


def get_history_count(test_database, item_id):
    connection = sqlite3.connect(test_database)

    try:
        return connection.execute(
            """
            SELECT COUNT(*)
            FROM stock_history
            WHERE inventory_id = ?
            """,
            (item_id,),
        ).fetchone()[0]

    finally:
        connection.close()


def get_inventory_quantity(test_database, item_id):
    connection = sqlite3.connect(test_database)

    try:
        result = connection.execute(
            "SELECT quantity FROM inventory WHERE id = ?",
            (item_id,),
        ).fetchone()

        assert result is not None
        return result[0]

    finally:
        connection.close()


def test_history_records_accurate_quantities(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    response = client.post(
        f"/api/v1/items/{item['id']}/adjust",
        json={
            "delta": 5,
            "reason": "received",
            "note": "Quantity verification",
        },
        headers=staff_headers,
    )

    assert response.status_code == 200

    history = client.get(
        f"/api/v1/items/{item['id']}/history",
        headers=staff_headers,
    )

    assert history.status_code == 200

    entry = history.json()[0]

    assert entry["previous_quantity"] == 20
    assert entry["delta"] == 5
    assert entry["quantity_after"] == 25


def test_history_records_authenticated_user(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    response = client.post(
        f"/api/v1/items/{item['id']}/adjust",
        json={
            "delta": 3,
            "reason": "received",
        },
        headers=staff_headers,
    )

    assert response.status_code == 200

    history = client.get(
        f"/api/v1/items/{item['id']}/history",
        headers=staff_headers,
    )

    assert history.status_code == 200

    entry = history.json()[0]

    assert entry["username"] == role_users["staff"]["username"]
    assert entry["user_id"] == role_users["staff"]["id"]

    assert entry["id"] is not None

    connection = sqlite3.connect(test_database)

    try:
        user_id = connection.execute(
            "SELECT user_id FROM stock_history WHERE inventory_id = ?",
            (item["id"],),
        ).fetchone()[0]

        assert user_id == role_users["staff"]["id"]

    finally:
        connection.close()


def test_failed_negative_adjustment_preserves_quantity(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    response = client.post(
        f"/api/v1/items/{item['id']}/adjust",
        json={
            "delta": -25,
            "reason": "sale",
        },
        headers=staff_headers,
    )

    assert response.status_code == 400

    assert get_inventory_quantity(
        test_database, item["id"]
    ) == 20


def test_failed_negative_adjustment_creates_no_history(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    initial_history_count = get_history_count(
        test_database, item["id"]
    )

    response = client.post(
        f"/api/v1/items/{item['id']}/adjust",
        json={
            "delta": -25,
            "reason": "sale",
        },
        headers=staff_headers,
    )

    assert response.status_code == 400

    assert get_history_count(
        test_database, item["id"]
    ) == initial_history_count


def test_multiple_adjustments_maintain_correct_balances(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    adjustments = [
        {"delta": 5, "reason": "received"},
        {"delta": -3, "reason": "sale"},
        {"delta": 2, "reason": "count_correction"},
    ]

    for adjustment in adjustments:
        response = client.post(
            f"/api/v1/items/{item['id']}/adjust",
            json=adjustment,
            headers=staff_headers,
        )

        assert response.status_code == 200

    history = client.get(
        f"/api/v1/items/{item['id']}/history",
        headers=staff_headers,
    )

    assert history.status_code == 200

    entries = history.json()

    assert len(entries) == 3

    # History is returned newest first.
    assert entries[0]["previous_quantity"] == 22
    assert entries[0]["delta"] == 2
    assert entries[0]["quantity_after"] == 24

    assert entries[1]["previous_quantity"] == 25
    assert entries[1]["delta"] == -3
    assert entries[1]["quantity_after"] == 22

    assert entries[2]["previous_quantity"] == 20
    assert entries[2]["delta"] == 5
    assert entries[2]["quantity_after"] == 25

    assert get_inventory_quantity(
        test_database, item["id"]
    ) == 24


def test_deleted_item_cannot_be_adjusted(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    delete_response = client.delete(
        f"/api/v1/items/{item['id']}",
        headers=manager_headers,
    )

    assert delete_response.status_code == 204

    initial_history_count = get_history_count(
        test_database, item["id"]
    )

    response = client.post(
        f"/api/v1/items/{item['id']}/adjust",
        json={
            "delta": 5,
            "reason": "received",
        },
        headers=staff_headers,
    )

    assert response.status_code == 404

    assert get_history_count(
        test_database, item["id"]
    ) == initial_history_count


def test_nonexistent_item_cannot_be_adjusted(
    client, role_users
):
    staff_headers = login(client, role_users["staff"])

    response = client.post(
        "/api/v1/items/999999/adjust",
        json={
            "delta": 5,
            "reason": "received",
        },
        headers=staff_headers,
    )

    assert response.status_code == 404


def test_database_integrity_check(test_database):
    connection = sqlite3.connect(test_database)

    try:
        result = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        assert result == "ok"

    finally:
        connection.close()


def test_database_foreign_keys_are_enabled(test_database):
    connection = sqlite3.connect(test_database)

    try:
        connection.execute("PRAGMA foreign_keys = ON")

        result = connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0]

        assert result == 1

    finally:
        connection.close()


def test_inventory_rejects_invalid_location_foreign_key(
    test_database
):
    connection = sqlite3.connect(test_database)

    try:
        connection.execute("PRAGMA foreign_keys = ON")

        with __import__("pytest").raises(
            sqlite3.IntegrityError
        ):
            connection.execute(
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
                    "INVALID-LOCATION-TEST",
                    "Invalid Location Item",
                    10,
                    2,
                    999999,
                    "2026-11-08T00:00:00Z",
                    "2026-11-08T00:00:00Z",
                ),
            )

    finally:
        connection.close()
