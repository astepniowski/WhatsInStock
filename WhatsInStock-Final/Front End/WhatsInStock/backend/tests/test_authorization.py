import sqlite3


def get_auth_headers(client, user):
    """Log in and return an authorization header."""

    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": user["username"],
            "password": user["password"],
        },
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


def get_existing_item(client, headers):
    """Retrieve an existing active inventory item."""

    response = client.get(
        "/api/v1/items",
        headers=headers,
    )

    assert response.status_code == 200

    items = response.json()["items"]

    assert len(items) > 0

    return items[0]


def get_location_id(test_database):
    """Retrieve an existing location from the test database."""

    connection = sqlite3.connect(test_database)

    try:
        result = connection.execute(
            "SELECT id FROM locations ORDER BY id LIMIT 1"
        ).fetchone()

        assert result is not None

        return result[0]

    finally:
        connection.close()


def test_staff_can_view_inventory(client, role_users):
    headers = get_auth_headers(client, role_users["staff"])

    response = client.get(
        "/api/v1/items",
        headers=headers,
    )

    assert response.status_code == 200


def test_manager_can_view_inventory(client, role_users):
    headers = get_auth_headers(client, role_users["manager"])

    response = client.get(
        "/api/v1/items",
        headers=headers,
    )

    assert response.status_code == 200


def test_admin_can_view_inventory(client, role_users):
    headers = get_auth_headers(client, role_users["admin"])

    response = client.get(
        "/api/v1/items",
        headers=headers,
    )

    assert response.status_code == 200


def test_staff_cannot_create_inventory_item(
    client,
    role_users,
    test_database,
):
    headers = get_auth_headers(client, role_users["staff"])

    payload = {
        "sku": "PYTEST-STAFF-001",
        "name": "Staff Restricted Item",
        "quantity": 10,
        "reorder_point": 2,
        "location_id": get_location_id(test_database),
    }

    response = client.post(
        "/api/v1/items",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 403


def test_manager_can_create_inventory_item(
    client,
    role_users,
    test_database,
):
    headers = get_auth_headers(client, role_users["manager"])

    payload = {
        "sku": "PYTEST-MANAGER-001",
        "name": "Manager Test Item",
        "quantity": 10,
        "reorder_point": 2,
        "location_id": get_location_id(test_database),
    }

    response = client.post(
        "/api/v1/items",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["sku"] == payload["sku"]


def test_admin_can_create_inventory_item(
    client,
    role_users,
    test_database,
):
    headers = get_auth_headers(client, role_users["admin"])

    payload = {
        "sku": "PYTEST-ADMIN-001",
        "name": "Admin Test Item",
        "quantity": 15,
        "reorder_point": 3,
        "location_id": get_location_id(test_database),
    }

    response = client.post(
        "/api/v1/items",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["sku"] == payload["sku"]


def test_staff_cannot_update_inventory_item(client, role_users):
    headers = get_auth_headers(client, role_users["staff"])

    item = get_existing_item(client, headers)

    response = client.patch(
        f"/api/v1/items/{item['id']}",
        json={"name": "Unauthorized Update"},
        headers=headers,
    )

    assert response.status_code == 403


def test_staff_cannot_delete_inventory_item(client, role_users):
    headers = get_auth_headers(client, role_users["staff"])

    item = get_existing_item(client, headers)

    response = client.delete(
        f"/api/v1/items/{item['id']}",
        headers=headers,
    )

    assert response.status_code == 403


def test_staff_cannot_view_deleted_items(client, role_users):
    headers = get_auth_headers(client, role_users["staff"])

    response = client.get(
        "/api/v1/items/deleted",
        headers=headers,
    )

    assert response.status_code == 403


def test_manager_can_view_deleted_items(client, role_users):
    headers = get_auth_headers(client, role_users["manager"])

    response = client.get(
        "/api/v1/items/deleted",
        headers=headers,
    )

    assert response.status_code == 200


def test_staff_cannot_manage_users(client, role_users):
    headers = get_auth_headers(client, role_users["staff"])

    response = client.get(
        "/api/v1/users",
        headers=headers,
    )

    assert response.status_code == 403


def test_manager_cannot_manage_users(client, role_users):
    headers = get_auth_headers(client, role_users["manager"])

    response = client.get(
        "/api/v1/users",
        headers=headers,
    )

    assert response.status_code == 403


def test_admin_can_manage_users(client, role_users):
    headers = get_auth_headers(client, role_users["admin"])

    response = client.get(
        "/api/v1/users",
        headers=headers,
    )

    assert response.status_code == 200