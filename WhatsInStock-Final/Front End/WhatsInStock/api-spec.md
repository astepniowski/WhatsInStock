# WhatsInStock API Specification

> **Version:** 1.4
> **Status:** Current implementation reference
> **Updated:** 2026-11-09
> **Companion:** [UI Specification](./ui-spec.md)
>
> This document describes the API implemented in the current WhatsInStock source snapshot. It is intended to match the current backend, not a proposed future design. If implementation changes, update this document with the same change.

## 0. Overview

WhatsInStock provides a FastAPI service for inventory management, stock adjustments and history, location management, reporting, authentication, and user administration. The API uses SQLite for persistence and exposes JSON endpoints under `/api/v1`.

### Implemented technology

- Python (the project has been developed and tested with Python 3.14)
- FastAPI
- SQLite using Python's `sqlite3` module and parameterized SQL
- Pydantic request models
- JWT bearer authentication using HS256
- `passlib` bcrypt hashing for new passwords, with legacy Argon2 verification support
- `python-dotenv` to load `backend/.env`

The implementation does **not** currently use an ORM. Database connections are opened through `app.database.get_db_connection()`.

## 1. Runtime and configuration

- API base path: `http://localhost:8000/api/v1`
- Health endpoint: `GET /health`
- The Vite development server proxies `/api` requests to `http://localhost:8000`.
- The database path is read from `WHATSINSTOCK_DATABASE_PATH`; when unset, the backend uses `data/whatsinstock.db` under the project root.
- `WHATSINSTOCK_SECRET_KEY` is required to sign and verify JWTs.
- `backend/.env` is loaded by `app/main.py` before application modules that read environment variables are imported.
- `initialize_database()` runs during FastAPI application startup. It creates the `users` and `stock_history` tables when absent and adds missing `note` and `user_id` columns to an existing `stock_history` table.

### Current implementation notes

- `GET /health` returns `{"status": "ok"}`.
- No CORS middleware is configured in the current `app/main.py`. Local development uses the Vite proxy. Cross-origin deployment behavior must be configured before deploying the frontend and API on separate origins.
- HTTPS is not configured by this FastAPI application itself; it must be provided by the deployment environment or reverse proxy.

## 2. Authentication and authorization

### Token behavior

- `POST /auth/login` is public.
- Successful login returns a JWT bearer token and `expires_in: 86400`.
- Tokens are signed with HS256 and expire after 24 hours.
- Authenticated requests use `Authorization: Bearer <token>`.
- Invalid, malformed, or expired tokens return 401.
- A token for a missing or inactive user is rejected.
- Login errors use a generic `Incorrect username or password` message.
- New password hashes use bcrypt. Existing Argon2 hashes can still be verified and are upgraded to bcrypt after a successful login when the password is within bcrypt's supported input length.
- Plaintext passwords are not returned by the API.

### Roles

Roles are `staff`, `manager`, and `admin`.

| Capability | Staff | Manager | Admin |
|---|:---:|:---:|:---:|
| View dashboard, inventory, reports, locations | Yes | Yes | Yes |
| View active item details and stock history | Yes | Yes | Yes |
| Adjust stock | Yes | Yes | Yes |
| Create, edit, and soft-delete inventory items | No | Yes | Yes |
| List deleted items, inspect deleted-item history, restore items | No | Yes | Yes |
| Create, edit, and delete locations | No | Yes | Yes |
| List and manage user accounts | No | No | Yes |
| View own profile and change own password | Yes | Yes | Yes |

Authorization is enforced in backend route dependencies using `get_current_user` and `require_roles`. The frontend also hides or protects role-specific controls, but backend authorization is authoritative.

## 3. Response conventions

- Request and response payloads use JSON unless a route returns no content.
- Standard FastAPI/Pydantic request validation errors return 422.
- Authentication failures return 401.
- Insufficient permissions return 403.
- Missing resources return 404.
- Duplicate SKU or username conflicts return 409.
- Stock adjustments that would produce negative stock return 400.
- Deleting a location that is referenced by inventory returns 409.
- Item deletion returns 204 with no response body.
- Timestamps are stored and returned as strings. Stock adjustment timestamps are generated in ISO 8601 UTC form with a `Z` suffix. Existing database timestamp values are returned as stored.

## 4. Endpoint reference

All paths below are relative to `/api/v1`.

### Authentication

#### `POST /auth/login`

Public. Exchanges username and password for a bearer token.

Request:

```json
{
  "username": "jdoe",
  "password": "example-password"
}
```

Response `200`:

```json
{
  "access_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

Invalid credentials or inactive account: `401`.

#### `GET /auth/me`

Authenticated. Returns the current user's public identity.

Response `200`:

```json
{
  "id": 7,
  "username": "jdoe",
  "role": "manager"
}
```

#### `GET /users/me`

Authenticated. Returns the current user's profile.

Response `200` contains `id`, `username`, `role`, `is_active`, and `created_at`.

The current frontend uses this endpoint to load the signed-in user's identity and role.

### Inventory

#### `GET /items`

Authenticated. Lists active inventory records. Soft-deleted records are excluded.

Query parameters:

| Parameter | Type | Default | Constraints / behavior |
|---|---|---:|---|
| `location_id` | integer | omitted | Must be greater than 0; filters by location |
| `below_reorder` | boolean | `false` | When true, returns items where quantity is less than or equal to reorder point |
| `search` | string | omitted | Matches SKU or item name |
| `limit` | integer | 50 | 1–200 |
| `offset` | integer | 0 | 0 or greater |

Response `200`:

```json
{
  "total": 1,
  "items": [
    {
      "id": 12,
      "sku": "WIDGET-001",
      "name": "Blue Widget",
      "quantity": 10,
      "reorder_point": 5,
      "location_id": 3,
      "created_at": "2026-10-02T15:30:00Z",
      "updated_at": "2026-10-02T15:30:00Z"
    }
  ]
}
```

The response item fields are selected by the endpoint; the example illustrates the common item shape. The frontend uses `id`, `sku`, `name`, `quantity`, `reorder_point`, `location_id`, `created_at`, and `updated_at`.

#### `POST /items`

Manager/admin. Creates an inventory item.

Request fields:

- `sku`: required string, 1–100 characters
- `name`: required string, 1–150 characters
- `quantity`: required integer, 0 or greater
- `reorder_point`: required integer, 0 or greater
- `location_id`: required integer, greater than 0

Extra fields are rejected. SKU and name are trimmed and cannot be blank.

Response `201`: created item.

Errors:
- `409` when the SKU already exists (including a SKU reserved by a soft-deleted item).
- `404` when the location does not exist.
- `422` for invalid input.

#### `GET /items/{item_id}`

Authenticated. Returns one active item.

Response `200`: item object.

Response `404`: item does not exist or is soft-deleted.

#### `PATCH /items/{item_id}`

Manager/admin. Updates one or more of `sku`, `name`, `reorder_point`, and `location_id`.

- `quantity` is not an accepted update field. Stock changes must use `/adjust`.
- At least one editable field must be supplied.
- Extra fields are rejected.
- Text fields are trimmed and cannot be blank.

Response `200`: updated item.

Errors:
- `404`: item or requested location does not exist.
- `409`: SKU already exists.
- `422`: invalid or unsupported fields, including attempts to change quantity.

#### `DELETE /items/{item_id}`

Manager/admin. Soft-deletes an active item. The database record and stock history are retained; deletion metadata is recorded.

Response `204`: no body.

Response `404`: item does not exist or is already deleted.

#### `GET /items/deleted`

Manager/admin. Returns soft-deleted items.

Query parameters:
- `limit`: default 50, minimum 1, maximum 200
- `offset`: default 0, minimum 0

Response `200`:

```json
{
  "total": 1,
  "items": [
    {
      "id": 12,
      "sku": "WIDGET-001",
      "name": "Blue Widget",
      "quantity": 10,
      "reorder_point": 5,
      "location_id": 3,
      "created_at": "2026-10-02T15:30:00Z",
      "updated_at": "2026-10-02T15:30:00Z",
      "deleted_at": "2026-10-03T15:30:00Z",
      "deleted_by": "manager1"
    }
  ]
}
```

#### `POST /items/{item_id}/restore`

Manager/admin. Restores the original soft-deleted item. Its ID, SKU, quantity, location, and stock history are retained; deletion metadata is cleared.

Response `200`: restored item.

Response `404`: no matching deleted item.

### Stock adjustments and history

#### `POST /items/{item_id}/adjust`

Authenticated. Adjusts stock and records the transaction.

Request:

```json
{
  "delta": -3,
  "reason": "sale",
  "note": "Order #8812"
}
```

Allowed reasons: `received`, `sale`, `damaged`, `count_correction`, `transfer`.

- `delta` must be a nonzero integer.
- `note` is optional and trimmed before storage.
- The operation updates inventory and inserts a history record in the same database transaction.
- The resulting quantity cannot be negative.

Response `200`: updated item.

Errors:
- `400`: zero delta or adjustment would make stock negative.
- `404`: active item does not exist.

#### `GET /items/{item_id}/history`

Authenticated. Returns stock history newest first.

Query parameters:
- `limit`: default 20, minimum 1, maximum 100
- `offset`: default 0, minimum 0

Each returned record includes `id`, `delta`, `previous_quantity`, `reason`, `note`, `quantity_after`, `username`, `user_id`, and `created_at`.

- Staff, managers, and admins can view history for active items.
- Only managers and admins can view history for soft-deleted items.
- A missing item returns 404.

### Reports

#### `GET /reports/low-stock`

Authenticated. Returns active inventory items where `quantity <= reorder_point`.

Query parameters:
- `location_id`: optional integer greater than 0
- `limit`: default 50, minimum 1, maximum 200
- `offset`: default 0, minimum 0

Response `200` uses the same paginated envelope as `GET /items`:

```json
{
  "total": 1,
  "items": []
}
```

### Locations

#### `GET /locations`

Authenticated. Returns all locations ordered by internal numeric ID.

Each location contains:
- `id`
- `name`
- `building`
- `floor`
- `description`

The legacy text identifier stored in the database is not exposed in the API response.

#### `POST /locations`

Manager/admin. Creates a location.

Request:

```json
{
  "name": "Main Warehouse",
  "building": "Building A",
  "floor": "1",
  "description": "Primary inventory storage"
}
```

- `name`: required, 1–100 characters
- `building`: required, 1–100 characters
- `floor`: required, 1–30 characters
- `description`: optional in practice; defaults to an empty string, maximum 500 characters
- Required text values are trimmed and cannot be blank.
- The backend generates the legacy text identifier internally.

Response `201`: location object.

Errors: `409` if the database rejects the insert; `422` for invalid input.

#### `PUT /locations/{location_id}`

Manager/admin. Replaces the editable location fields (`name`, `building`, `floor`, `description`) using the same request schema as creation.

Response `200`: updated location.

Errors: `404` if the location does not exist; `422` for invalid input.

#### `DELETE /locations/{location_id}`

Manager/admin. Deletes a location only when no inventory rows reference it.

Response `200`:

```json
{
  "message": "Location deleted successfully.",
  "id": 3
}
```

Errors:
- `404`: location does not exist.
- `409`: one or more inventory records reference the location. The check includes records regardless of soft-delete status.

### User administration

All administrative user-management endpoints require the `admin` role.

#### `GET /users`

Returns all accounts ordered by username. Each user contains `id`, `username`, `role`, `is_active`, and `created_at`.

#### `POST /users`

Creates an account.

Request:

```json
{
  "username": "jdoe",
  "password": "example-password",
  "role": "staff"
}
```

- Username: 3–50 characters.
- Password: at least 8 characters.
- Role: `staff`, `manager`, or `admin`; defaults to `staff`.

Response `201`: created user, without password/hash.

Errors: `400` invalid role; `409` duplicate username; `422` schema validation error.

#### `PUT /users/{user_id}`

Updates username and/or role. At least one of these fields must be supplied. The API prevents demoting the last active administrator.

Response `200`: updated user.

Errors: `400` invalid role, empty update, or last-active-admin protection; `404` user not found; `409` duplicate username.

#### `PATCH /users/{user_id}/status`

Activates or deactivates an account.

Request:

```json
{
  "is_active": false
}
```

The API prevents an administrator from deactivating their own account and prevents deactivation of the last active administrator.

Response `200`: updated user.

Errors: `400` for prohibited deactivation; `404` user not found.

### Self-service account operations

#### `GET /users/me`

Authenticated. Returns `id`, `username`, `role`, `is_active`, and `created_at` for the current account.

#### `PUT /users/me/password`

Authenticated. Changes the current user's password.

Request:

```json
{
  "current_password": "old-password",
  "new_password": "new-password-at-least-eight"
}
```

The current password must be correct; the new password must contain at least 8 characters.

Response `200`:

```json
{
  "message": "Password updated successfully"
}
```

Incorrect current password returns `400`.

## 5. Database and transaction behavior

- The backend uses SQLite through `sqlite3`.
- Connections enable SQLite foreign-key enforcement.
- SQL values are passed through parameter placeholders (`?`); dynamic query fragments are assembled from fixed, allow-listed field names and filter conditions.
- Inventory stock changes use explicit transactions (`BEGIN IMMEDIATE`) so the inventory quantity and history entry are committed together.
- `stock_history` stores the item reference, quantity change, previous quantity, new quantity, reason, actor identity, user ID, timestamp, and optional note.
- Inventory soft deletion uses `is_deleted`, `deleted_at`, and `deleted_by` fields.
- Active inventory and low-stock queries exclude soft-deleted rows.
- Deleted SKUs remain reserved because duplicate SKU checks include deleted records.
- The location table retains a legacy text identifier column for database compatibility; new values are generated internally and the API does not expose it.

## 6. Testing

The backend test suite includes tests for:
- Authentication and token behavior
- Role authorization
- Health endpoint
- Inventory CRUD and query behavior
- Input validation
- Stock adjustment transactions and history
- Concurrent inventory adjustments
- History access permissions
- Soft-delete and restore behavior
- Location management
- Low-stock reports
- User administration and self-service account operations

Tests use an isolated SQLite test database configured through environment variables by `tests/conftest.py`. The baseline test database is `test_data/whatsinstock_test.db` and must be present to reproduce the suite from a complete project checkout.

## 7. Current implementation limitations

The following are current implementation facts, not intended future behavior:

- No login rate limiting.
- No refresh-token endpoint; users sign in again after the 24-hour token expires.
- No general audit log beyond stock adjustment history and item deletion metadata.
- No CORS middleware is configured in the current FastAPI app. The local Vite proxy is used for development.
- No ORM; SQLite is accessed using Python's `sqlite3` module.
- No server-side inventory sorting parameter.
- User administration and self-service account endpoints are implemented.
- Location create/update/delete endpoints are implemented for managers and admins.
- Production HTTPS and deployment-specific secret management are outside the current API application.

## Changelog

| Version | Date | Change |
|---|---|---|
| 1.1 | 2026-10-19 | Initial versioned API specification. |
| 1.2 | 2026-11-08 | Documented soft-delete/restore, deleted-item listing and history permissions, reserved deleted SKUs, user administration, and self-service account endpoints. |
| 1.3 | 2026-11-09 | Updated the specification to match the current implementation, including manager/admin location management, current user/profile endpoints, direct SQLite access, route behavior, validation, and current limitations. |
| 1.4 | 2026-11-09 | Re-audited against the newest uploaded project source. Corrected the `GET /items` response example: the list endpoint selects item fields explicitly and does not return `is_deleted`. |
