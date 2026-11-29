
def login(client, user):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": user["username"],
            "password": user["password"],
        },
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


def location_payload():
    return {
        "name": "Test Storage",
        "building": "Building Z",
        "floor": "1",
        "description": "Temporary test location",
    }


def test_staff_can_view_locations(client, role_users):
    headers = login(client, role_users["staff"])
    response = client.get("/api/v1/locations", headers=headers)
    assert response.status_code == 200


def test_manager_can_view_locations(client, role_users):
    headers = login(client, role_users["manager"])
    response = client.get("/api/v1/locations", headers=headers)
    assert response.status_code == 200


def test_admin_can_view_locations(client, role_users):
    headers = login(client, role_users["admin"])
    response = client.get("/api/v1/locations", headers=headers)
    assert response.status_code == 200


def test_locations_have_expected_fields(client, role_users):
    headers = login(client, role_users["staff"])
    response = client.get("/api/v1/locations", headers=headers)

    assert response.status_code == 200

    locations = response.json()
    assert len(locations) > 0

    for location in locations:
        assert "id" in location
        assert "name" in location
        assert "building" in location
        assert "floor" in location
        assert "description" in location
        assert "location_id" not in location


def test_locations_are_ordered_by_id(client, role_users):
    headers = login(client, role_users["staff"])
    response = client.get("/api/v1/locations", headers=headers)

    assert response.status_code == 200

    ids = [location["id"] for location in response.json()]
    assert ids == sorted(ids)


def test_locations_require_authentication(client):
    response = client.get("/api/v1/locations")
    assert response.status_code == 401


def test_admin_can_create_location(client, role_users):
    headers = login(client, role_users["admin"])

    response = client.post(
        "/api/v1/locations",
        json=location_payload(),
        headers=headers,
    )

    assert response.status_code == 201

    created = response.json()
    assert created["name"] == "Test Storage"
    assert created["building"] == "Building Z"
    assert created["floor"] == "1"
    assert created["description"] == "Temporary test location"
    assert "id" in created
    assert "location_id" not in created


def test_manager_can_create_location(client, role_users):
    headers = login(client, role_users["manager"])

    response = client.post(
        "/api/v1/locations",
        json=location_payload(),
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Test Storage"


def test_staff_cannot_create_location(client, role_users):
    headers = login(client, role_users["staff"])

    response = client.post(
        "/api/v1/locations",
        json=location_payload(),
        headers=headers,
    )

    assert response.status_code == 403


def test_admin_can_create_locations_with_same_details(
    client, role_users
):
    headers = login(client, role_users["admin"])

    first = client.post(
        "/api/v1/locations",
        json=location_payload(),
        headers=headers,
    )

    second = client.post(
        "/api/v1/locations",
        json=location_payload(),
        headers=headers,
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] != second.json()["id"]


def test_admin_can_update_location(client, role_users):
    headers = login(client, role_users["admin"])

    created = client.post(
        "/api/v1/locations",
        json=location_payload(),
        headers=headers,
    )

    assert created.status_code == 201
    location_id = created.json()["id"]

    updated_payload = {
        "name": "Updated Storage",
        "building": "Building Y",
        "floor": "2",
        "description": "Updated description",
    }

    response = client.put(
        f"/api/v1/locations/{location_id}",
        json=updated_payload,
        headers=headers,
    )

    assert response.status_code == 200

    updated = response.json()
    assert updated["id"] == location_id
    assert updated["name"] == "Updated Storage"
    assert updated["building"] == "Building Y"
    assert updated["floor"] == "2"
    assert updated["description"] == "Updated description"
    assert "location_id" not in updated


def test_manager_can_update_location(client, role_users):
    headers = login(client, role_users["manager"])

    created = client.post(
        "/api/v1/locations",
        json=location_payload(),
        headers=headers,
    )

    assert created.status_code == 201
    location_id = created.json()["id"]

    updated_payload = {
        "name": "Manager Updated Storage",
        "building": "Building M",
        "floor": "3",
        "description": "Updated by manager",
    }

    response = client.put(
        f"/api/v1/locations/{location_id}",
        json=updated_payload,
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Manager Updated Storage"
    assert response.json()["description"] == "Updated by manager"


def test_staff_cannot_update_location(client, role_users):
    headers = login(client, role_users["staff"])

    response = client.put(
        "/api/v1/locations/5",
        json=location_payload(),
        headers=headers,
    )

    assert response.status_code == 403


def test_admin_cannot_update_nonexistent_location(
    client, role_users
):
    headers = login(client, role_users["admin"])

    response = client.put(
        "/api/v1/locations/999999",
        json=location_payload(),
        headers=headers,
    )

    assert response.status_code == 404


def test_admin_can_delete_unused_location(client, role_users):
    headers = login(client, role_users["admin"])

    created = client.post(
        "/api/v1/locations",
        json=location_payload(),
        headers=headers,
    )

    assert created.status_code == 201
    location_id = created.json()["id"]

    response = client.delete(
        f"/api/v1/locations/{location_id}",
        headers=headers,
    )

    assert response.status_code == 200

    remaining = client.get(
        "/api/v1/locations",
        headers=headers,
    ).json()

    assert all(item["id"] != location_id for item in remaining)


def test_manager_can_delete_unused_location(client, role_users):
    headers = login(client, role_users["manager"])

    created = client.post(
        "/api/v1/locations",
        json=location_payload(),
        headers=headers,
    )

    assert created.status_code == 201
    location_id = created.json()["id"]

    response = client.delete(
        f"/api/v1/locations/{location_id}",
        headers=headers,
    )

    assert response.status_code == 200

    remaining = client.get(
        "/api/v1/locations",
        headers=headers,
    ).json()

    assert all(item["id"] != location_id for item in remaining)


def test_location_with_inventory_cannot_be_deleted(
    client, role_users
):
    headers = login(client, role_users["admin"])

    response = client.delete(
        "/api/v1/locations/5",
        headers=headers,
    )

    assert response.status_code == 409


def test_manager_cannot_delete_location_with_inventory(
    client, role_users
):
    headers = login(client, role_users["manager"])

    response = client.delete(
        "/api/v1/locations/5",
        headers=headers,
    )

    assert response.status_code == 409


def test_staff_cannot_delete_location(client, role_users):
    headers = login(client, role_users["staff"])

    response = client.delete(
        "/api/v1/locations/5",
        headers=headers,
    )

    assert response.status_code == 403


def test_admin_cannot_delete_nonexistent_location(
    client, role_users
):
    headers = login(client, role_users["admin"])

    response = client.delete(
        "/api/v1/locations/999999",
        headers=headers,
    )

    assert response.status_code == 404


def test_location_validation_rejects_blank_required_fields(
    client, role_users
):
    headers = login(client, role_users["admin"])

    payload = location_payload()
    payload["name"] = "   "

    response = client.post(
        "/api/v1/locations",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 422
