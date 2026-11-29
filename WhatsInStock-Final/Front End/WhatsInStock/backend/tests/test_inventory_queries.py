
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

        return [row[0] for row in rows]

    finally:
        connection.close()


def create_item(
    client,
    headers,
    location_id,
    sku,
    name,
    quantity=20,
    reorder_point=5,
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


def test_search_inventory_by_name(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    location_id = get_locations(test_database)[0]

    create_item(
        client, headers, location_id,
        "QUERY-NAME-001", "Unique Searchable Widget",
    )

    response = client.get(
        "/api/v1/items",
        params={"search": "Searchable Widget"},
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["items"][0]["name"] == "Unique Searchable Widget"


def test_search_inventory_by_sku(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    location_id = get_locations(test_database)[0]

    create_item(
        client, headers, location_id,
        "QUERY-SKU-UNIQUE-001", "SKU Search Item",
    )

    response = client.get(
        "/api/v1/items",
        params={"search": "QUERY-SKU-UNIQUE-001"},
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["items"][0]["sku"] == "QUERY-SKU-UNIQUE-001"


def test_search_inventory_with_no_matches(
    client, role_users
):
    headers = login(client, role_users["staff"])

    response = client.get(
        "/api/v1/items",
        params={"search": "NO-SUCH-INVENTORY-ITEM-987654"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert response.json()["items"] == []


def test_search_trims_surrounding_whitespace(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    location_id = get_locations(test_database)[0]

    create_item(
        client, headers, location_id,
        "QUERY-TRIM-001", "Trim Search Test",
    )

    response = client.get(
        "/api/v1/items",
        params={"search": "  Trim Search Test  "},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_filter_inventory_by_location(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    locations = get_locations(test_database)

    assert len(locations) >= 2

    create_item(
        client, headers, locations[0],
        "QUERY-LOC-001", "Location Filter One",
    )

    create_item(
        client, headers, locations[1],
        "QUERY-LOC-002", "Location Filter Two",
    )

    response = client.get(
        "/api/v1/items",
        params={"location_id": locations[0]},
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] >= 1

    for item in data["items"]:
        assert item["location_id"] == locations[0]


def test_filter_inventory_below_reorder_point(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    location_id = get_locations(test_database)[0]

    create_item(
        client, headers, location_id,
        "QUERY-LOW-001", "Below Reorder Item",
        quantity=2,
        reorder_point=5,
    )

    create_item(
        client, headers, location_id,
        "QUERY-NORMAL-001", "Normal Reorder Item",
        quantity=20,
        reorder_point=5,
    )

    response = client.get(
        "/api/v1/items",
        params={"below_reorder": True},
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] >= 1

    for item in data["items"]:
        assert item["quantity"] <= item["reorder_point"]


def test_filter_includes_items_exactly_at_reorder_point(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    location_id = get_locations(test_database)[0]

    create_item(
        client, headers, location_id,
        "QUERY-EXACT-001", "Exact Reorder Item",
        quantity=5,
        reorder_point=5,
    )

    response = client.get(
        "/api/v1/items",
        params={
            "search": "QUERY-EXACT-001",
            "below_reorder": True,
        },
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_inventory_pagination_limit(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    location_id = get_locations(test_database)[0]

    for number in range(3):
        create_item(
            client, headers, location_id,
            f"QUERY-PAGE-{number:03}",
            f"Pagination Item {number}",
        )

    response = client.get(
        "/api/v1/items",
        params={"limit": 2},
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 2
    assert data["total"] >= 3


def test_inventory_pagination_offset(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    location_id = get_locations(test_database)[0]

    for number in range(3):
        create_item(
            client, headers, location_id,
            f"QUERY-OFFSET-{number:03}",
            f"Offset Item {number}",
        )

    first_page = client.get(
        "/api/v1/items",
        params={"limit": 2, "offset": 0},
        headers=headers,
    )

    second_page = client.get(
        "/api/v1/items",
        params={"limit": 2, "offset": 2},
        headers=headers,
    )

    assert first_page.status_code == 200
    assert second_page.status_code == 200

    first_ids = {
        item["id"] for item in first_page.json()["items"]
    }

    second_ids = {
        item["id"] for item in second_page.json()["items"]
    }

    assert first_ids.isdisjoint(second_ids)


def test_inventory_pagination_returns_total_count(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    location_id = get_locations(test_database)[0]

    for number in range(3):
        create_item(
            client, headers, location_id,
            f"QUERY-TOTAL-{number:03}",
            f"Total Count Item {number}",
        )

    response = client.get(
        "/api/v1/items",
        params={"limit": 1},
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] >= 3
    assert len(data["items"]) == 1


def test_combined_inventory_filters(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    location_id = get_locations(test_database)[0]

    create_item(
        client, headers, location_id,
        "QUERY-COMBINED-001", "Combined Filter Target",
        quantity=2,
        reorder_point=5,
    )

    create_item(
        client, headers, location_id,
        "QUERY-COMBINED-002", "Combined Filter Normal",
        quantity=20,
        reorder_point=5,
    )

    response = client.get(
        "/api/v1/items",
        params={
            "location_id": location_id,
            "below_reorder": True,
            "search": "Combined Filter",
        },
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["items"][0]["sku"] == "QUERY-COMBINED-001"


def test_deleted_items_excluded_from_inventory_list(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    location_id = get_locations(test_database)[0]

    item = create_item(
        client, headers, location_id,
        "QUERY-DELETED-001", "Deleted Query Item",
    )

    delete_response = client.delete(
        f"/api/v1/items/{item['id']}",
        headers=headers,
    )

    assert delete_response.status_code == 204

    response = client.get(
        "/api/v1/items",
        params={"search": "QUERY-DELETED-001"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert response.json()["items"] == []


def test_inventory_list_requires_authentication(client):
    response = client.get("/api/v1/items")

    assert response.status_code == 401


def test_invalid_location_filter_rejected(
    client, role_users
):
    headers = login(client, role_users["staff"])

    response = client.get(
        "/api/v1/items",
        params={"location_id": 0},
        headers=headers,
    )

    assert response.status_code == 422


def test_invalid_limit_rejected(client, role_users):
    headers = login(client, role_users["staff"])

    response = client.get(
        "/api/v1/items",
        params={"limit": 0},
        headers=headers,
    )

    assert response.status_code == 422


def test_limit_above_maximum_rejected(client, role_users):
    headers = login(client, role_users["staff"])

    response = client.get(
        "/api/v1/items",
        params={"limit": 201},
        headers=headers,
    )

    assert response.status_code == 422


def test_negative_offset_rejected(client, role_users):
    headers = login(client, role_users["staff"])

    response = client.get(
        "/api/v1/items",
        params={"offset": -1},
        headers=headers,
    )

    assert response.status_code == 422


def test_inventory_results_ordered_by_id(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    location_id = get_locations(test_database)[0]

    for number in range(3):
        create_item(
            client, headers, location_id,
            f"QUERY-ORDER-{number:03}",
            f"Order Item {number}",
        )

    response = client.get(
        "/api/v1/items",
        params={"search": "QUERY-ORDER"},
        headers=headers,
    )

    assert response.status_code == 200

    ids = [
        item["id"]
        for item in response.json()["items"]
    ]

    assert ids == sorted(ids)
