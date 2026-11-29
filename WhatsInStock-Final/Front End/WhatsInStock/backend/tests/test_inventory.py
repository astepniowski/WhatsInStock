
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


def create_item(client, headers, test_database, sku="TEST-INV-001"):
    payload = {
        "sku": sku,
        "name": "Pytest Inventory Item",
        "quantity": 20,
        "reorder_point": 5,
        "location_id": get_location_id(test_database),
    }

    response = client.post(
        "/api/v1/items",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 201

    return response.json()


def test_inventory_item_creation(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    item = create_item(
        client, headers, test_database
    )

    assert item["sku"] == "TEST-INV-001"
    assert item["name"] == "Pytest Inventory Item"
    assert item["quantity"] == 20


def test_inventory_item_retrieval(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    item = create_item(
        client, headers, test_database
    )

    response = client.get(
        f"/api/v1/items/{item['id']}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == item["id"]


def test_inventory_item_update(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    item = create_item(
        client, headers, test_database
    )

    response = client.patch(
        f"/api/v1/items/{item['id']}",
        json={"name": "Updated Pytest Item"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Pytest Item"


def test_duplicate_sku_rejected(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    create_item(client, headers, test_database)

    response = client.post(
        "/api/v1/items",
        json={
            "sku": "TEST-INV-001",
            "name": "Duplicate Item",
            "quantity": 5,
            "reorder_point": 2,
            "location_id": get_location_id(test_database),
        },
        headers=headers,
    )

    assert response.status_code == 409


def test_empty_inventory_update_rejected(client, role_users, test_database):
    headers = login(client, role_users["manager"])
    item = create_item(client, headers, test_database)

    response = client.patch(
        f"/api/v1/items/{item['id']}",
        json={},
        headers=headers,
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "At least one field must be provided for an update"


def test_inventory_item_soft_delete(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    item = create_item(
        client, headers, test_database
    )

    response = client.delete(
        f"/api/v1/items/{item['id']}",
        headers=headers,
    )

    assert response.status_code == 204

    # Deleted items should no longer appear in normal retrieval.
    response = client.get(
        f"/api/v1/items/{item['id']}",
        headers=headers,
    )

    assert response.status_code == 404


def test_deleted_inventory_item_can_be_restored(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    item = create_item(
        client, headers, test_database
    )

    delete_response = client.delete(
        f"/api/v1/items/{item['id']}",
        headers=headers,
    )

    assert delete_response.status_code == 204

    restore_response = client.post(
        f"/api/v1/items/{item['id']}/restore",
        headers=headers,
    )

    assert restore_response.status_code == 200

    assert restore_response.json()["id"] == item["id"]

    get_response = client.get(
        f"/api/v1/items/{item['id']}",
        headers=headers,
    )

    assert get_response.status_code == 200


def test_stock_adjustment_increases_quantity(
    client, role_users, test_database
):
    headers = login(client, role_users["staff"])

    item = create_item(
        client,
        login(client, role_users["manager"]),
        test_database,
    )

    response = client.post(
        f"/api/v1/items/{item['id']}/adjust",
        json={
            "delta": 5,
            "reason": "received",
            "note": "Pytest stock receipt",
        },
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["quantity"] == 25


def test_stock_adjustment_decreases_quantity(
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
            "delta": -5,
            "reason": "sale",
            "note": "Pytest stock sale",
        },
        headers=staff_headers,
    )

    assert response.status_code == 200
    assert response.json()["quantity"] == 15


def test_stock_adjustment_cannot_create_negative_quantity(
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


def test_zero_stock_adjustment_rejected(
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
            "delta": 0,
            "reason": "count_correction",
        },
        headers=staff_headers,
    )

    assert response.status_code == 400


def test_stock_adjustment_creates_history(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    adjustment = client.post(
        f"/api/v1/items/{item['id']}/adjust",
        json={
            "delta": 3,
            "reason": "received",
            "note": "History verification",
        },
        headers=staff_headers,
    )

    assert adjustment.status_code == 200

    history = client.get(
        f"/api/v1/items/{item['id']}/history",
        headers=staff_headers,
    )

    assert history.status_code == 200

    entries = history.json()

    assert len(entries) >= 1
    assert entries[0]["delta"] == 3
    assert entries[0]["reason"] == "received"
    assert entries[0]["note"] == "History verification"
