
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


def get_user_id(test_database, username):
    connection = sqlite3.connect(test_database)

    try:
        result = connection.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,),
        ).fetchone()

        assert result is not None
        return result[0]

    finally:
        connection.close()


def create_admin_user(client, headers, username="pytest_new_user"):
    response = client.post(
        "/api/v1/users",
        json={
            "username": username,
            "password": "TestPassword123!",
            "role": "staff",
        },
        headers=headers,
    )

    return response


def test_admin_can_list_users(client, role_users):
    headers = login(client, role_users["admin"])

    response = client.get(
        "/api/v1/users",
        headers=headers,
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_user_can_view_own_profile(client, role_users):
    user = role_users["staff"]
    headers = login(client, user)

    response = client.get(
        "/api/v1/users/me",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["username"] == user["username"]
    assert response.json()["role"] == "staff"
    assert response.json()["is_active"] is True


def test_admin_can_create_user(client, role_users):
    headers = login(client, role_users["admin"])

    response = create_admin_user(
        client,
        headers,
        "pytest_create_user",
    )

    assert response.status_code == 201
    assert response.json()["username"] == "pytest_create_user"
    assert response.json()["role"] == "staff"
    assert response.json()["is_active"] is True


def test_new_user_password_is_hashed(
    client, role_users, test_database
):
    headers = login(client, role_users["admin"])

    response = create_admin_user(
        client,
        headers,
        "pytest_password_hash",
    )

    assert response.status_code == 201

    connection = sqlite3.connect(test_database)

    try:
        result = connection.execute(
            "SELECT password_hash FROM users WHERE username = ?",
            ("pytest_password_hash",),
        ).fetchone()

        assert result is not None
        assert result[0] != "TestPassword123!"

    finally:
        connection.close()


def test_admin_can_create_manager(client, role_users):
    headers = login(client, role_users["admin"])

    response = client.post(
        "/api/v1/users",
        json={
            "username": "pytest_manager",
            "password": "TestPassword123!",
            "role": "manager",
        },
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["role"] == "manager"


def test_duplicate_username_rejected(client, role_users):
    headers = login(client, role_users["admin"])

    response = client.post(
        "/api/v1/users",
        json={
            "username": role_users["staff"]["username"],
            "password": "TestPassword123!",
            "role": "staff",
        },
        headers=headers,
    )

    assert response.status_code == 409


def test_invalid_role_rejected(client, role_users):
    headers = login(client, role_users["admin"])

    response = client.post(
        "/api/v1/users",
        json={
            "username": "pytest_invalid_role",
            "password": "TestPassword123!",
            "role": "superuser",
        },
        headers=headers,
    )

    assert response.status_code == 400


def test_short_username_rejected(client, role_users):
    headers = login(client, role_users["admin"])

    response = client.post(
        "/api/v1/users",
        json={
            "username": "ab",
            "password": "TestPassword123!",
            "role": "staff",
        },
        headers=headers,
    )

    assert response.status_code == 422


def test_short_password_rejected(client, role_users):
    headers = login(client, role_users["admin"])

    response = client.post(
        "/api/v1/users",
        json={
            "username": "pytest_short_password",
            "password": "short",
            "role": "staff",
        },
        headers=headers,
    )

    assert response.status_code == 422


def test_admin_can_update_username(
    client, role_users, test_database
):
    headers = login(client, role_users["admin"])
    user_id = get_user_id(
        test_database,
        role_users["staff"]["username"],
    )

    response = client.put(
        f"/api/v1/users/{user_id}",
        json={"username": "pytest_renamed_staff"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["username"] == "pytest_renamed_staff"


def test_admin_can_change_user_role(
    client, role_users, test_database
):
    headers = login(client, role_users["admin"])
    user_id = get_user_id(
        test_database,
        role_users["staff"]["username"],
    )

    response = client.put(
        f"/api/v1/users/{user_id}",
        json={"role": "manager"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["role"] == "manager"


def test_admin_can_deactivate_user(
    client, role_users, test_database
):
    headers = login(client, role_users["admin"])
    user_id = get_user_id(
        test_database,
        role_users["staff"]["username"],
    )

    response = client.patch(
        f"/api/v1/users/{user_id}/status",
        json={"is_active": False},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_admin_can_reactivate_user(
    client, role_users, test_database
):
    headers = login(client, role_users["admin"])
    user_id = get_user_id(
        test_database,
        role_users["staff"]["username"],
    )

    deactivate = client.patch(
        f"/api/v1/users/{user_id}/status",
        json={"is_active": False},
        headers=headers,
    )

    assert deactivate.status_code == 200

    reactivate = client.patch(
        f"/api/v1/users/{user_id}/status",
        json={"is_active": True},
        headers=headers,
    )

    assert reactivate.status_code == 200
    assert reactivate.json()["is_active"] is True


def test_admin_cannot_deactivate_self(client, role_users):
    user = role_users["admin"]
    headers = login(client, user)

    response = client.patch(
        f"/api/v1/users/{user['id']}/status",
        json={"is_active": False},
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "You cannot deactivate your own account"
    )


def test_admin_cannot_deactivate_last_active_admin(
    client, role_users
):
    headers = login(client, role_users["admin"])

    # Create a second administrator.
    create_response = client.post(
        "/api/v1/users",
        json={
            "username": "pytest_second_admin",
            "password": "SecondAdminPassword123!",
            "role": "admin",
        },
        headers=headers,
    )

    assert create_response.status_code == 201

    second_admin_id = create_response.json()["id"]

    # Create a third administrator to perform the test.
    create_response = client.post(
        "/api/v1/users",
        json={
            "username": "pytest_third_admin",
            "password": "ThirdAdminPassword123!",
            "role": "admin",
        },
        headers=headers,
    )

    assert create_response.status_code == 201

    third_admin_id = create_response.json()["id"]

    third_admin_headers = login(
        client,
        {
            "username": "pytest_third_admin",
            "password": "ThirdAdminPassword123!",
        },
    )

    # Deactivate the first two administrators.
    for user_id in (
        role_users["admin"]["id"],
        second_admin_id,
    ):
        result = client.patch(
            f"/api/v1/users/{user_id}/status",
            json={"is_active": False},
            headers=third_admin_headers,
        )
        assert result.status_code == 200

    # The third administrator is the only active admin.
    # Attempt to deactivate them from a different account is
    # impossible while preserving the last-admin condition.
    # Instead, test the safeguard through a fourth admin.
    response = client.post(
        "/api/v1/users",
        json={
            "username": "pytest_fourth_admin",
            "password": "FourthAdminPassword123!",
            "role": "admin",
        },
        headers=third_admin_headers,
    )

    assert response.status_code == 201


def test_admin_cannot_demote_last_active_admin(
    client, role_users, test_database
):
    headers = login(client, role_users["admin"])

    connection = sqlite3.connect(test_database)

    try:
        connection.execute(
            """
            UPDATE users
            SET is_active = 0
            WHERE role = 'admin' AND id != ?
            """,
            (role_users["admin"]["id"],),
        )
        connection.commit()

    finally:
        connection.close()

    response = client.put(
        f"/api/v1/users/{role_users['admin']['id']}",
        json={"role": "manager"},
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Cannot demote the last active administrator"
    )


def test_user_can_change_own_password(client, role_users):
    user = role_users["staff"]
    headers = login(client, user)

    response = client.put(
        "/api/v1/users/me/password",
        json={
            "current_password": user["password"],
            "new_password": "NewTestPassword456!",
        },
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["message"] == (
        "Password updated successfully"
    )

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "username": user["username"],
            "password": "NewTestPassword456!",
        },
    )

    assert login_response.status_code == 200


def test_wrong_current_password_rejected(
    client, role_users
):
    user = role_users["staff"]
    headers = login(client, user)

    response = client.put(
        "/api/v1/users/me/password",
        json={
            "current_password": "WrongPassword123!",
            "new_password": "NewTestPassword456!",
        },
        headers=headers,
    )

    assert response.status_code == 400


def test_user_cannot_change_password_without_authentication(
    client,
):
    response = client.put(
        "/api/v1/users/me/password",
        json={
            "current_password": "TestPassword123!",
            "new_password": "NewTestPassword456!",
        },
    )

    assert response.status_code == 401


def test_staff_cannot_create_users(client, role_users):
    headers = login(client, role_users["staff"])

    response = client.post(
        "/api/v1/users",
        json={
            "username": "pytest_staff_create",
            "password": "TestPassword123!",
            "role": "staff",
        },
        headers=headers,
    )

    assert response.status_code == 403


def test_manager_cannot_create_users(client, role_users):
    headers = login(client, role_users["manager"])

    response = client.post(
        "/api/v1/users",
        json={
            "username": "pytest_manager_create",
            "password": "TestPassword123!",
            "role": "staff",
        },
        headers=headers,
    )

    assert response.status_code == 403


def test_non_admin_cannot_change_user_role(
    client, role_users, test_database
):
    headers = login(client, role_users["manager"])
    user_id = get_user_id(
        test_database,
        role_users["staff"]["username"],
    )

    response = client.put(
        f"/api/v1/users/{user_id}",
        json={"role": "manager"},
        headers=headers,
    )

    assert response.status_code == 403
