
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


def get_locations(test_database):
    connection = sqlite3.connect(test_database)

    try:
        rows = connection.execute(
            "SELECT id FROM locations ORDER BY id"
        ).fetchall()

        assert len(rows) >= 2

        return [row[0] for row in rows]

    finally:
        connection.close()


def create_report_item(
    client,
    headers,
    location_id,
    sku,
    name,
    quantity,
    reorder_point,
):
    response = client.post(
        "/api/v1/items",
        json={
            "sku": sku,
            "name": name,
            "quantity": quantity,
            "reorder_point": reorder_point,
            "location_id": location_id,
        },
        headers=headers,
    )

    assert response.status_code == 201

    return response.json()


def test_low_stock_report_identifies_low_stock_items(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    locations = get_locations(test_database)

    create_report_item(
        client, headers, locations[0],
        "REPORT-LOW-001", "Low Stock Item",
        2, 5,
    )

    create_report_item(
        client, headers, locations[0],
        "REPORT-NORMAL-001", "Normal Stock Item",
        20, 5,
    )

    response = client.get(
        "/api/v1/reports/low-stock",
        headers=headers,
    )

    assert response.status_code == 200

    report = response.json()
    assert "total" in report
    assert "items" in report

    items = report["items"]

    item_skus = [item["sku"] for item in items]

    assert "REPORT-LOW-001" in item_skus
    assert "REPORT-NORMAL-001" not in item_skus


def test_low_stock_report_includes_items_at_reorder_point(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    locations = get_locations(test_database)

    create_report_item(
        client, headers, locations[0],
        "REPORT-REORDER-001", "Reorder Point Item",
        5, 5,
    )

    response = client.get(
        "/api/v1/reports/low-stock",
        headers=headers,
    )

    assert response.status_code == 200

    item_skus = [
        item["sku"]
        for item in response.json()["items"]
    ]

    assert "REPORT-REORDER-001" in item_skus


def test_low_stock_report_excludes_deleted_items(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    locations = get_locations(test_database)

    item = create_report_item(
        client, headers, locations[0],
        "REPORT-DELETED-001", "Deleted Low Stock Item",
        1, 5,
    )

    delete_response = client.delete(
        f"/api/v1/items/{item['id']}",
        headers=headers,
    )

    assert delete_response.status_code == 204

    response = client.get(
        "/api/v1/reports/low-stock",
        headers=headers,
    )

    assert response.status_code == 200

    item_skus = [
        item["sku"]
        for item in response.json()["items"]
    ]

    assert "REPORT-DELETED-001" not in item_skus


def test_low_stock_report_filters_by_location(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    locations = get_locations(test_database)

    create_report_item(
        client, headers, locations[0],
        "REPORT-LOC-001", "Location One Low Stock",
        1, 5,
    )

    create_report_item(
        client, headers, locations[1],
        "REPORT-LOC-002", "Location Two Low Stock",
        2, 5,
    )

    response = client.get(
        "/api/v1/reports/low-stock",
        params={"location_id": locations[0]},
        headers=headers,
    )

    assert response.status_code == 200

    items = response.json()["items"]

    assert len(items) > 0

    for item in items:
        assert item["location_id"] == locations[0]


def test_low_stock_report_rejects_invalid_location_id(
    client, role_users
):
    headers = login(client, role_users["manager"])

    response = client.get(
        "/api/v1/reports/low-stock",
        params={"location_id": 0},
        headers=headers,
    )

    assert response.status_code == 422


def test_low_stock_report_requires_authentication(client):
    response = client.get("/api/v1/reports/low-stock")

    assert response.status_code == 401


def test_low_stock_report_is_sorted(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    locations = get_locations(test_database)

    create_report_item(
        client, headers, locations[0],
        "REPORT-SORT-001", "Zebra Item",
        3, 5,
    )

    create_report_item(
        client, headers, locations[0],
        "REPORT-SORT-002", "Apple Item",
        3, 5,
    )

    create_report_item(
        client, headers, locations[0],
        "REPORT-SORT-003", "Lowest Item",
        1, 5,
    )

    response = client.get(
        "/api/v1/reports/low-stock",
        headers=headers,
    )

    assert response.status_code == 200

    items = response.json()["items"]

    quantities = [item["quantity"] for item in items]

    assert quantities == sorted(quantities)

    equal_quantity_names = [
        item["name"]
        for item in items
        if item["quantity"] == 3
    ]

    assert equal_quantity_names == sorted(equal_quantity_names)

def test_low_stock_report_returns_total_before_pagination(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    locations = get_locations(test_database)

    create_report_item(
        client, headers, locations[0],
        "REPORT-PAGE-001", "Pagination Item One",
        1, 5,
    )

    create_report_item(
        client, headers, locations[0],
        "REPORT-PAGE-002", "Pagination Item Two",
        2, 5,
    )

    response = client.get(
        "/api/v1/reports/low-stock",
        params={"limit": 1, "offset": 0},
        headers=headers,
    )

    assert response.status_code == 200

    report = response.json()

    assert report["total"] >= 2
    assert len(report["items"]) == 1


def test_low_stock_report_supports_offset(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    locations = get_locations(test_database)

    create_report_item(
        client, headers, locations[0],
        "REPORT-OFFSET-001", "Offset Item One",
        1, 5,
    )

    create_report_item(
        client, headers, locations[0],
        "REPORT-OFFSET-002", "Offset Item Two",
        2, 5,
    )

    first_response = client.get(
        "/api/v1/reports/low-stock",
        params={"limit": 1, "offset": 0},
        headers=headers,
    )

    second_response = client.get(
        "/api/v1/reports/low-stock",
        params={"limit": 1, "offset": 1},
        headers=headers,
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_report = first_response.json()
    second_report = second_response.json()

    assert first_report["total"] == second_report["total"]
    assert len(first_report["items"]) == 1
    assert len(second_report["items"]) == 1

    assert (
        first_report["items"][0]["id"]
        != second_report["items"][0]["id"]
    )


def test_low_stock_report_rejects_invalid_pagination(
    client, role_users
):
    headers = login(client, role_users["manager"])

    invalid_requests = [
        {"limit": 0},
        {"limit": 201},
        {"offset": -1},
    ]

    for params in invalid_requests:
        response = client.get(
            "/api/v1/reports/low-stock",
            params=params,
            headers=headers,
        )

        assert response.status_code == 422