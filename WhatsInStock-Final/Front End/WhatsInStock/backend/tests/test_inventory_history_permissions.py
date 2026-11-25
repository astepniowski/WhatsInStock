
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
    import sqlite3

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
            "sku": "HISTORY-PERMISSION-001",
            "name": "History Permission Test Item",
            "quantity": 20,
            "reorder_point": 5,
            "location_id": get_location_id(test_database),
        },
        headers=headers,
    )

    assert response.status_code == 201
    return response.json()


def create_history_entries(client, item_id, headers, count=3):
    for _ in range(count):
        response = client.post(
            f"/api/v1/items/{item_id}/adjust",
            json={
                "delta": 1,
                "reason": "received",
                "note": "Permission test",
            },
            headers=headers,
        )

        assert response.status_code == 200


def delete_item(client, item_id, headers):
    response = client.delete(
        f"/api/v1/items/{item_id}",
        headers=headers,
    )

    assert response.status_code == 204


def test_history_requires_authentication(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])

    item = create_item(
        client, manager_headers, test_database
    )

    response = client.get(
        f"/api/v1/items/{item['id']}/history"
    )

    assert response.status_code == 401


def test_staff_can_view_active_item_history(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    create_history_entries(
        client, item["id"], staff_headers
    )

    response = client.get(
        f"/api/v1/items/{item['id']}/history",
        headers=staff_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 3


def test_staff_cannot_view_deleted_item_history(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    create_history_entries(
        client, item["id"], staff_headers
    )

    delete_item(
        client, item["id"], manager_headers
    )

    response = client.get(
        f"/api/v1/items/{item['id']}/history",
        headers=staff_headers,
    )

    assert response.status_code == 403


def test_manager_can_view_deleted_item_history(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])

    item = create_item(
        client, manager_headers, test_database
    )

    create_history_entries(
        client, item["id"], manager_headers
    )

    delete_item(
        client, item["id"], manager_headers
    )

    response = client.get(
        f"/api/v1/items/{item['id']}/history",
        headers=manager_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 3


def test_admin_can_view_deleted_item_history(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    admin_headers = login(client, role_users["admin"])

    item = create_item(
        client, manager_headers, test_database
    )

    create_history_entries(
        client, item["id"], manager_headers
    )

    delete_item(
        client, item["id"], manager_headers
    )

    response = client.get(
        f"/api/v1/items/{item['id']}/history",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 3


def test_history_for_nonexistent_item_returns_404(
    client, role_users
):
    staff_headers = login(client, role_users["staff"])

    response = client.get(
        "/api/v1/items/999999/history",
        headers=staff_headers,
    )

    assert response.status_code == 404


def test_history_pagination_limit(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    create_history_entries(
        client, item["id"], staff_headers, count=5
    )

    response = client.get(
        f"/api/v1/items/{item['id']}/history?limit=2",
        headers=staff_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_history_pagination_offset(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    create_history_entries(
        client, item["id"], staff_headers, count=5
    )

    all_history = client.get(
        f"/api/v1/items/{item['id']}/history?limit=100",
        headers=staff_headers,
    )

    paginated_history = client.get(
        f"/api/v1/items/{item['id']}/history?limit=2&offset=2",
        headers=staff_headers,
    )

    assert all_history.status_code == 200
    assert paginated_history.status_code == 200

    assert (
        paginated_history.json()
        == all_history.json()[2:4]
    )


def test_history_rejects_invalid_pagination(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    response = client.get(
        f"/api/v1/items/{item['id']}/history?limit=0",
        headers=staff_headers,
    )

    assert response.status_code == 422

    response = client.get(
        f"/api/v1/items/{item['id']}/history?limit=101",
        headers=staff_headers,
    )

    assert response.status_code == 422

    response = client.get(
        f"/api/v1/items/{item['id']}/history?offset=-1",
        headers=staff_headers,
    )

    assert response.status_code == 422
