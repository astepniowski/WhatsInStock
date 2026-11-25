def test_login_success(client, auth_users):
    user = auth_users["active"]

    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": user["username"],
            "password": user["password"],
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["token_type"] == "bearer"
    assert data["expires_in"] == 86400
    assert isinstance(data["access_token"], str)
    assert len(data["access_token"]) > 0


def test_login_wrong_password(client, auth_users):
    user = auth_users["active"]

    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": user["username"],
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_login_unknown_username(client):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": "nonexistent_pytest_user",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 401


def test_login_inactive_account(client, auth_users):
    user = auth_users["inactive"]

    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": user["username"],
            "password": user["password"],
        },
    )

    assert response.status_code == 401


def test_get_current_user_with_valid_token(client, auth_users):
    user = auth_users["active"]

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "username": user["username"],
            "password": user["password"],
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    assert response.json() == {
        "id": user["id"],
        "username": user["username"],
        "role": "staff",
    }


def test_get_current_user_without_token(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


def test_get_current_user_with_invalid_token(client):
    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer invalid-token"
        },
    )

    assert response.status_code == 401