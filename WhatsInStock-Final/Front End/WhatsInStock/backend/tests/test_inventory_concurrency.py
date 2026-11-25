
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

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
            "sku": "CONCURRENCY-TEST-001",
            "name": "Concurrency Test Item",
            "quantity": 20,
            "reorder_point": 5,
            "location_id": get_location_id(test_database),
        },
        headers=headers,
    )

    assert response.status_code == 201
    return response.json()


def run_concurrent_adjustments(
    client, item_id, headers, adjustments
):
    barrier = Barrier(len(adjustments))

    def submit_adjustment(delta):
        barrier.wait(timeout=15)

        return client.post(
            f"/api/v1/items/{item_id}/adjust",
            json={
                "delta": delta,
                "reason": (
                    "received" if delta > 0 else "sale"
                ),
            },
            headers=headers,
        )

    with ThreadPoolExecutor(
        max_workers=len(adjustments)
    ) as executor:
        futures = [
            executor.submit(submit_adjustment, delta)
            for delta in adjustments
        ]

        return [future.result(timeout=30) for future in futures]


def verify_final_quantity_and_history(
    client,
    item_id,
    headers,
    initial_quantity,
    adjustments,
):
    # Every concurrent request must succeed.
    responses = run_concurrent_adjustments(
        client,
        item_id,
        headers,
        adjustments,
    )

    assert all(
        response.status_code == 200
        for response in responses
    ), [
        response.text for response in responses
        if response.status_code != 200
    ]

    expected_quantity = (
        initial_quantity + sum(adjustments)
    )

    # Verify final inventory quantity.
    inventory_response = client.get(
        f"/api/v1/items/{item_id}",
        headers=headers,
    )

    assert inventory_response.status_code == 200
    assert inventory_response.json()["quantity"] == expected_quantity

    # Verify that every adjustment generated a history record.
    history_response = client.get(
        f"/api/v1/items/{item_id}/history?limit=100",
        headers=headers,
    )

    assert history_response.status_code == 200

    history = history_response.json()

    assert len(history) == len(adjustments)

    # API returns newest first. Reverse to check the
    # quantity progression in chronological order.
    chronological_history = list(reversed(history))

    running_quantity = initial_quantity

    for entry in chronological_history:
        assert entry["previous_quantity"] == running_quantity

        assert (
            entry["quantity_after"]
            == running_quantity + entry["delta"]
        )

        running_quantity = entry["quantity_after"]

    assert running_quantity == expected_quantity


def test_concurrent_stock_increases(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    adjustments = [1] * 8

    verify_final_quantity_and_history(
        client,
        item["id"],
        staff_headers,
        20,
        adjustments,
    )


def test_concurrent_stock_decreases(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    adjustments = [-1] * 8

    verify_final_quantity_and_history(
        client,
        item["id"],
        staff_headers,
        20,
        adjustments,
    )


def test_concurrent_mixed_stock_adjustments(
    client, role_users, test_database
):
    manager_headers = login(client, role_users["manager"])
    staff_headers = login(client, role_users["staff"])

    item = create_item(
        client, manager_headers, test_database
    )

    adjustments = [
        3, -2, 5, -1, 2, -3, 4, -2
    ]

    verify_final_quantity_and_history(
        client,
        item["id"],
        staff_headers,
        20,
        adjustments,
    )
