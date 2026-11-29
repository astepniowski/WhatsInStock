# API Spec v1.1

> **Version:** 1.1 · **Status:** source of truth for the backend · **Last imported:** 2026-10-19
> **Working draft (Google Doc):** https://docs.google.com/document/d/1OauqaBEso-VROK8JVmxeGBw2GIRO2ZyP_f2DP6m0ivI/edit
> **Companion:** [UI Spec](./ui-spec.md)
>
> Spec changes count only once they land in this file via a pull request. Record each change in the [Changelog](#changelog).

## 0) Overview

This FastAPI service will integrate with the rest of WhatInStock’s architecture to provide cloud capabilities to the service. It will allow the client facing interface to interact with and make requests to our remote AWS stack. At a high level, the API will allow users to interact with the database (store, morph, or request data from it), and also enable authentication with dedicated endpoints.

### Tech Stack

The required technologies to implement the API are as follows:

- Python 3.14.x
- FastAPI
- SQlite
- passlib

## 1) Setup and running

**Tentative, will update with specific steps once it’s more clearly defined in the project architecture.**

## 2) Conventions

This section details what endpoints are required for the project, and provide the basic structure and functionality the component needs in order to enable the MVP. This list should not be considered exhaustive, and is subject to change with the changing / growing requirements of the project at large.

**Base URL:** http://localhost:8000/api/v1

### Authentication

All endpoints except POST /auth/login require an authentication token. Tokens should expire after 24 hours. A 401 means the token is missing, expired or invalid; a 403 means the token is valid but the user's role does not permit the action.

Roles are ordered staff < manager < admin; a higher role may do everything a lower role may do. Minimum role per endpoint:

| **Endpoint** | **Minimum role** |
| --- | --- |
| POST /auth/login | none (public) |
| GET /auth/me | staff |
| GET /items, GET /items/{id}, GET /items/{id}/history | staff |
| GET /locations, GET /reports/low-stock | staff |
| POST /items/{id}/adjust | staff |
| POST /items, PATCH /items/{id}, DELETE /items/{id} | manager |

### Response Table

A set of standard conventions for the API is defined below:

| **Status** | **Meaning** |
| --- | --- |
| 200 | Ok |
| 201 | Created |
| 204 | Deleted, no body |
| 400 | Bad request |
| 404 | Resource not found |
| 409 | Conflict |
| 422 | Validation error |

When designing the API, mostly in the case of an error or unexpected behavior, it is expected to respond with the appropriate status code that corresponds to the problem. This allows for more graceful error handling, and provides a consistent way for the software to determine the state of the request.

Additionally, the API should adhere to the following conventions:

- All requests and response bodies are JSON
- Timestamps are standardized ISO 8601 in UTC (2026-10-02T15:30:00Z)
- Errors return {“detail” message}, and validation errors return a 422 in standard FastAPI convention.

## 3) Endpoints

### Items

**POST /items**

**Auth Required: Yes**

*Create a new inventory item*

**Request body:**

```json
{
  "sku":
  "name":
  "quantity":
  "reorder_point":
  "location_id":
}
```

```json
{
  "id":
  "sku":
  "name":
  "quantity":
  "reorder_point":
  "location_id":
  "created_at": {timestamp}
  "updated_at": {timestamp}
}
```

**Response:** 201

**Errors:** 409 if sku already exists, 404 if location_id does not exist

**GET /items**

**Auth Required: Yes**

*Retrieve the specified inventory items. Query params:* location_id, below_reorder = true, search (matches name or SKU), limit (default 50, max 200), offset (default 0)

```json
{
  "total": 1,
  "items": [ { "...item object..." } ]
}
```

**Response:** 200

### Stock Adjustments

**POST /items/{id}/adjust**

**Auth Required: Yes**

*Increase or decrease the quantity. Prefer this over a* PATCH *so every change is recorded in history.*

```json
{
  "delta": -15,
  "reason": "sale",
  "note": "Order #8812"
}
```

**Response:** 200

**“Reason” can be one of the following (architect as an ENUM):**

- received
- sale
- damaged
- count_correction
- transfer

**Response:** 200 - the updated item

**Errors:** 400 if the resulting stock would be negative

**GET /items/{id}/history**

**Auth Required: Yes**

Returns adjustments for an item, newest first.

```json
[
  {
    "id": 910,
    "delta": -15,
    "reason": "sale",
    "note": "Order #8812",
    "quantity_after": 105,
    "user_id": 7,
    "created_at": "2026-10-02T16:02:11Z"
  }
]
```

### Reports

**GET /reports/low-stock**

**Auth Required?: Yes**

*Items where quantity <= reorder_point, optionally should be able to be filtered by location_id. Same shape as* **GET /items***.*

### Items (single item)

**GET /items/{id}**

**Auth Required: Yes**

*Retrieve a single item by id. The response is the item object returned by POST /items.*

**Response: 200**

**Errors: 404 if the item does not exist**

**PATCH /items/{id}**

**Auth Required: Yes (manager or admin)**

*Update an item's details. Any subset of sku, name, reorder_point and location_id may be sent. quantity is not accepted here: use POST /items/{id}/adjust so that every stock change is recorded in history.*

**Request body:**

```json
{
  "name": "Widget, blue",
  "reorder_point": 30
}
```

**Response: 200 - the updated item**

**Errors: 404 if the item does not exist, 409 if the new sku already exists, 422 if quantity is included**

**DELETE /items/{id}**

**Auth Required: Yes (manager or admin)**

*Delete an item. Its adjustment history rows are kept.*

**Response: 204**

**Errors: 404 if the item does not exist**

### Locations

**GET /locations**

**Auth Required: Yes**

*List all locations, used by the frontend to populate location filters and dropdowns. Read-only: locations are seeded in the database (see section 4).*

```json
[
  {
    "id": 3,
    "name": "Main warehouse"
  }
]
```

**Response: 200**

### Authentication

**POST /auth/login**

**Auth Required: No**

*Exchange credentials to receive a bearer token*

**Request body:**

```json
{
  "username": "jdoe",
  "password": "something"
}
```

```json
{
  "access_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

**Response:** 200

**Errors:** 401 for invalid credentials. The error message should be deliberately generic where it doesn't reveal whether the username or password was wrong for security purposes.

**GET /auth/me**

*Auth Required: Yes. Returns the currently authenticated user (id, username, role). Useful for the frontend to confirm a stored token is still valid.*

```json
{
  "id": 7,
  "username": "jdoe",
  "role": "manager"
}
```

## 4) Limitations and Scoping

Creating and modifying users and locations is out of scope for the MVP. Both are seeded directly in the database. Locations can be read through GET /locations so the frontend can populate filters; there is no endpoint for listing or managing users. This document can be revised later to bring that functionality into scope.

### The MVP

In order to fulfill the requirements for a MVP (minimum viable product), the API must allow users to create, and modify items to be stored within the production SQlite database. Users must be able to log in, and query basic information about the database regarding its items relative to their user and selected location.

## 5) Security, Testing, and the Definition of “done”

**Before the unit can be considered “done” and ready for integration, it must meet all the MVP requirement (section 4), and additionally conform to the following:**

- The automated unit tests, and integration tests must all pass before merge.
- Data validation must be performed and verified according to the outlined procedures
- Code is reviewed by Claude Fable / GPT Astra to detect bugs and security issues within the interface.
- Code is reviewed manually by another collaborator on the project
- All below security measures are considered and included within the test suite.

### Testing

Unit and integration tests must be designed before merge. These tests should ensure the unit performs as expected, and that potential errors are handled gracefully in an encapsulated environment.

Integration tests should be designed to ensure that the API integrates seamlessly with other components within the project. Most notably, the frontend UI and the cloud architecture.

Before any **git push** or **git merge** request, the automated test suite for both unit and integrations should pass for the full suite.This process should be automated and a requirement - I will take the liberty of architecting this myself.

### Security

**The following security measures must be conformed to to adhere to our definition of done and the MVP standard:**

#### Authentication

- JWT bearer tokens issued by the **POST /auth/login** endpoint are signed with HS256 using the **SECRET_KEY** from the .env. Never commit this value; the example in .env.example is a placeholder.
- Access tokens expire after 24 hours. Expired or otherwise malformed tokens return 401.
- Passwords are hashed using bcrypt (via **passlib)** before storage. Plaintext passwords are **NEVER** logged or returned.
- Login errors are generic to avoid revealing usernames that exist (previously mentioned)

#### Authorization

- Roles: admin, manager, staff. Each endpoint’s required role is listed in the API reference.
- Enforced through a require_role() dependency, not inside the route bodies so checks cannot be accidently skipped.
- Insufficient role returns a 403

#### Input Validation

- All request bodies are validated by Pydantic schemas; invalid input returns 422 before reaching business logic.
- Query params have explicit bounds (limit <= 200, delta must be non zero, etc)
- Database access goes through the ORM with parameterized queries - no raw SQL string formatting. This is defensive against both errors and SQL injection attacks.
#### Transport and configuration

- All secrets and connection strings come from environment variables; nothing sensitive is in the repo.
- CORS is restricted to the frontend origin
- HTTPS is expected in production, local development can run over HTTP

#### Known limitations / out of scope

- No rate limiting, including on POST /auth/login.
- No refresh tokens; users sign in again after the 24-hour access token expires.
- No audit logging beyond stock adjustments
- Secrets are managed via .env rather than a secrets manager

## Changelog

| Version | Date | Change |
| --- | --- | --- |
| 1.1 | 2026-10-19 | Imported from the Google Doc working draft into the repo as the versioned source of truth. |
