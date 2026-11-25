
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


def create_payload(test_database, **overrides):
    payload = {
        "sku": "VALIDATION-001",
        "name": "Validation Test Item",
        "quantity": 10,
        "reorder_point": 5,
        "location_id": get_location_id(test_database),
    }

    payload.update(overrides)
    return payload


def create_item(client, headers, test_database, payload=None):
    response = client.post(
        "/api/v1/items",
        json=payload or create_payload(test_database),
        headers=headers,
    )

    return response


def test_blank_sku_rejected(client, role_users, test_database):
    headers = login(client, role_users["manager"])

    response = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, sku="   "),
    )

    assert response.status_code == 422


def test_blank_name_rejected(client, role_users, test_database):
    headers = login(client, role_users["manager"])

    response = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, name="   "),
    )

    assert response.status_code == 422


def test_sku_whitespace_is_trimmed(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    response = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, sku="  TRIM-SKU-001  "),
    )

    assert response.status_code == 201
    assert response.json()["sku"] == "TRIM-SKU-001"


def test_name_whitespace_is_trimmed(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    response = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, name="  Trimmed Name  "),
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Trimmed Name"


def test_sku_maximum_length_accepted(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    response = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, sku="S" * 100),
    )

    assert response.status_code == 201


def test_sku_over_maximum_length_rejected(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    response = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, sku="S" * 101),
    )

    assert response.status_code == 422


def test_name_maximum_length_accepted(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    response = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, name="N" * 150),
    )

    assert response.status_code == 201


def test_name_over_maximum_length_rejected(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    response = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, name="N" * 151),
    )

    assert response.status_code == 422


def test_negative_quantity_rejected(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    response = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, quantity=-1),
    )

    assert response.status_code == 422


def test_negative_reorder_point_rejected(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    response = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, reorder_point=-1),
    )

    assert response.status_code == 422


def test_zero_quantity_accepted(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    response = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, quantity=0),
    )

    assert response.status_code == 201
    assert response.json()["quantity"] == 0


def test_zero_reorder_point_accepted(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    response = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, reorder_point=0),
    )

    assert response.status_code == 201
    assert response.json()["reorder_point"] == 0


def test_nonexistent_location_rejected(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    response = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, location_id=999999),
    )

    assert response.status_code == 404


def test_duplicate_sku_case_insensitive(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    first = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, sku="CASE-SENSITIVE-001"),
    )

    assert first.status_code == 201

    second = create_item(
        client,
        headers,
        test_database,
        create_payload(test_database, sku="case-sensitive-001"),
    )

    assert second.status_code == 409


def test_extra_inventory_field_rejected(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    payload = create_payload(test_database)
    payload["unexpected_field"] = "not allowed"

    response = create_item(
        client, headers, test_database, payload
    )

    assert response.status_code == 422


def test_missing_required_inventory_field_rejected(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    payload = create_payload(test_database)
    del payload["name"]

    response = create_item(
        client, headers, test_database, payload
    )

    assert response.status_code == 422


def test_update_rejects_blank_name(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    created = create_item(
        client, headers, test_database
    )

    assert created.status_code == 201

    response = client.patch(
        f"/api/v1/items/{created.json()['id']}",
        json={"name": "   "},
        headers=headers,
    )

    assert response.status_code == 422


def test_update_rejects_negative_reorder_point(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    created = create_item(
        client, headers, test_database
    )

    assert created.status_code == 201

    response = client.patch(
        f"/api/v1/items/{created.json()['id']}",
        json={"reorder_point": -1},
        headers=headers,
    )

    assert response.status_code == 422


def test_update_rejects_nonexistent_location(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    created = create_item(
        client, headers, test_database
    )

    assert created.status_code == 201

    response = client.patch(
        f"/api/v1/items/{created.json()['id']}",
        json={"location_id": 999999},
        headers=headers,
    )

    assert response.status_code == 404


def test_update_rejects_null_name(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    created = create_item(
        client, headers, test_database
    )

    assert created.status_code == 201

    response = client.patch(
        f"/api/v1/items/{created.json()['id']}",
        json={"name": None},
        headers=headers,
    )

    assert response.status_code == 422


def test_invalid_stock_adjustment_reason_rejected(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    created = create_item(
        client, manager_headers, test_database
    )

    response = client.post(
        f"/api/v1/items/{created.json()['id']}/adjust",
        json={
            "delta": 5,
            "reason": "invalid_reason",
        },
        headers=staff_headers,
    )

    assert response.status_code == 422


def test_extra_stock_adjustment_field_rejected(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    created = create_item(
        client, manager_headers, test_database
    )

    response = client.post(
        f"/api/v1/items/{created.json()['id']}/adjust",
        json={
            "delta": 5,
            "reason": "received",
            "unexpected_field": "not allowed",
        },
        headers=staff_headers,
    )

    assert response.status_code == 422


def test_rejected_update_does_not_change_existing_item(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])

    created = create_item(
        client, headers, test_database
    )

    original = created.json()

    response = client.patch(
        f"/api/v1/items/{original['id']}",
        json={"name": "   "},
        headers=headers,
    )

    assert response.status_code == 422

    retrieval = client.get(
        f"/api/v1/items/{original['id']}",
        headers=headers,
    )

    assert retrieval.status_code == 200
    assert retrieval.json()["name"] == original["name"]
