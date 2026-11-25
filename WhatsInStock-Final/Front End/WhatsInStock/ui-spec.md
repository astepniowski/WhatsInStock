# WhatsInStock UI Specification

> **Version:** 1.3
> **Status:** Current implementation reference
> **Updated:** 2026-11-09
> **Companion:** [API Specification](./api-spec.md)
>
> This document describes the screens and interactions present in the current React application source snapshot. It records implemented behavior and known differences; it is not a proposed redesign.

## 0. Overview

WhatsInStock is a browser-based inventory management application. Users sign in and interact with inventory, stock adjustments, reports, storage locations, deleted inventory records, and (for administrators) user accounts.

### Implemented technology

- JavaScript
- React 18
- Vite
- React Router
- Axios through a shared API client module
- CSS stylesheets (`App.css` and `index.css`)
- Browser `sessionStorage` for the bearer token

The current implementation uses Axios, not the Fetch API.

## 1. Routes and access

| Route | Screen | Access | Purpose |
|---|---|---|---|
| `/login` | Login | Public | Authenticate |
| `/` | Dashboard | Authenticated | Inventory summary and low-stock overview |
| `/items` | Inventory | Authenticated | Search, filter, and paginate active inventory |
| `/items/new` | Add Inventory Item | Manager/admin | Create an item |
| `/items/:id` | Item Details | Authenticated | View item, adjust stock, inspect history |
| `/items/:id/edit` | Edit Inventory Item | Manager/admin | Edit item details without changing quantity |
| `/deleted-items` | Deleted Items | Manager/admin | Review, inspect history, and restore deleted items |
| `/locations` | Locations | Authenticated | Browse and manage storage locations according to role |
| `/reports` | Inventory Reports | Authenticated | Inventory totals, low-stock totals, and low-stock by location |
| `/users` | User Management | Admin | Create, edit, activate/deactivate, and search user accounts |

Unknown routes redirect to `/`.

### Route protection

- Unauthenticated users are redirected to `/login`; the requested location is saved so the application can return to it after successful login.
- Manager/admin routes are protected in the frontend.
- A user who reaches a restricted route without the required role sees a `403 - Access Denied` page.
- Backend role checks independently enforce permissions.

## 2. Shared application shell

Authenticated screens use a shared application shell and navigation.

The application provides navigation to the main dashboard, inventory, locations, reports, and role-restricted features where configured. The shell also provides the signed-in user's identity/role and sign-out/account controls.

The account settings component is available from the application shell as an account modal rather than a standalone `/account` route. It displays the user's profile and provides a password-change form.

## 3. Login

**Route:** `/login`
**API:** `POST /auth/login`, followed by `GET /users/me`

### Behavior

- Username and password are required.
- Browser password managers are supported through autocomplete attributes.
- The password field is masked.
- During submission, the sign-in button is disabled and displays a signing-in state.
- Successful login loads the current user profile and role, then navigates to the originally requested path or `/`.
- Authentication failures display an error message.
- If redirected because a token expired or became invalid, the page displays: “Your session has expired. Please sign in again.”
- An already authenticated user is redirected to `/`.

### Session storage

- The access token is stored in `sessionStorage` under `whatsinstock_access_token`.
- The token is not stored in `localStorage`.
- The shared API client adds the bearer token to requests.
- A 401 from a non-login request clears the stored token and redirects to `/login?expired=true`.
- A 403 does not log the user out.

### Current UI behavior

The login form does not currently include a show/hide password toggle. The password field is not explicitly cleared after an authentication error. The expired-session notice is rendered using the application's error-message styling.

## 4. Dashboard

**Route:** `/`

The dashboard displays an overview of inventory and low-stock information. It includes summary statistics and navigation/quick links to inventory-related screens.

The dashboard is intended as a read-only overview; inventory edits and stock changes take place on the inventory/item screens.

The current implementation loads dashboard information through inventory, location, and low-stock API requests. Manager/admin users also have access to deleted-item information where the dashboard requests it.

### Current behavior and limitations

- The dashboard displays summary information and a low-stock table.
- Low-stock rows link to their item detail pages.
- Quick links provide navigation to inventory, locations, reports, item creation for manager/admin users, and deleted items for manager/admin users.
- Dashboard requests are coordinated with `Promise.all`; if a required request rejects, the dashboard reports a page-level error rather than independently rendering every panel.
- The current dashboard does not implement independent per-panel retry behavior described in earlier design drafts.

## 5. Inventory

**Route:** `/items`
**API:** `GET /items`, `GET /locations`

### Data and filters

The inventory screen displays:
- SKU
- Item name
- Quantity
- Reorder point
- Location
- Last updated
- Created date

A low-stock label is displayed when quantity is less than or equal to the reorder point.

Users can:
- Search by SKU or item name.
- Filter by location.
- Filter to items at or below reorder point.
- Change page size (25, 50, or 100).
- Navigate between pages.

### URL state and pagination

Search, location, low-stock filter, limit, and offset are represented in the URL query string. Changing a filter resets offset to zero. Pagination uses the API's `total` value and displays the current range and page information.

The default UI page size is 25. Supported UI page sizes are 25, 50, and 100. The API itself defaults to 50 and allows up to 200.

### Current UI behavior

- The SKU is a link to the item detail page; the entire table row is not clickable.
- The Add Item link is displayed to manager/admin users.
- A generic “No matching inventory items found” row is displayed when the current result set is empty.
- A page-level error message is shown when inventory cannot be loaded.
- A dedicated retry control and distinct empty-database versus filtered-empty messages are not currently implemented.

## 6. Add Inventory Item

**Route:** `/items/new`
**Access:** Manager/admin
**API:** `GET /locations`, `POST /items`

The form includes:
- SKU
- Item name
- Location
- Starting quantity
- Reorder point

The shared `ItemForm` component is used for create and edit flows.

On successful creation, the application navigates to `/items/:id` and displays a success message. The user can return to inventory without creating an item.

The location list is loaded before the form is displayed. While locations load, the page displays a loading message. If no locations are available, the page displays an explanatory message instead of the form.

Client-side field validation is implemented in the shared form; the backend Pydantic schema remains authoritative. The API rejects duplicate SKUs with 409 and invalid request data with 422.

## 7. Item Details and stock adjustments

**Route:** `/items/:id`
**Access:** Authenticated
**API:** `GET /items/{id}`, `GET /items/{id}/history`, `POST /items/{id}/adjust`, `DELETE /items/{id}`

The item detail screen displays:
- Item name and SKU
- Current quantity
- Reorder point and low-stock indicator
- Location
- Created and last-updated timestamps
- Stock adjustment form
- Stock history table

### Stock adjustment

All authenticated roles can adjust stock.

The current form accepts a signed, nonzero whole-number quantity change. Positive values increase stock and negative values decrease stock. The user selects a reason from:
- `received`
- `sale`
- `damaged`
- `count_correction`
- `transfer`

An optional note may also be entered.

The API rejects a change that would result in negative stock with HTTP 400. Successful adjustments update the item and create a history record. The detail page refreshes the item and history after a successful adjustment.

### Stock history

The page loads the first 20 history records and offers a Load More History control when a full page of 20 records was returned. History is displayed newest first.

The current table displays date, change, reason, quantity after, user ID, and note. The backend also returns previous quantity and username, but the active item-detail table does not display all of those fields.

### Item editing and deletion

Manager/admin users see Edit Item and Delete Item controls.

- Edit navigates to `/items/:id/edit`.
- Delete prompts for confirmation, sends the API soft-delete request, and navigates back to inventory on success.
- The backend retains the item and history in Deleted Items.

## 8. Edit Inventory Item

**Route:** `/items/:id/edit`
**Access:** Manager/admin
**API:** `GET /items/{id}`, `GET /locations`, `PATCH /items/{id}`

The edit page loads the item and location list and uses the shared `ItemForm` component.

Editable fields:
- SKU
- Name
- Location
- Reorder point

Quantity is not changed through this form. Stock changes must be performed from the item detail page.

The page submits only changed fields. On success it returns to the item detail page and displays an update message. If the item cannot be loaded, an error and link back to inventory are displayed.

## 9. Deleted Items

**Route:** `/deleted-items`
**Access:** Manager/admin
**API:** `GET /items/deleted`, `GET /items/{id}/history`, `POST /items/{id}/restore`

The page displays:
- SKU
- Item name
- Quantity
- Location
- Deletion date
- Deleted by
- View History and Restore actions

The current UI requests the first 200 deleted records (`limit=200`, `offset=0`) and displays the API total. The API supports further pages, but the current UI does not provide deleted-item pagination.

### Deleted-item history

Users can expand a deleted item to view its stock history. The UI requests up to 100 history records for the selected item and displays date, previous quantity, change, new quantity, reason, username, and note.

### Restore

Manager/admin users can restore an item after confirming the action. The backend restores the original record rather than creating a replacement. On success, the deleted list refreshes and a success message is displayed. If restoration fails, the error is displayed and the item remains in the list.

## 10. Locations

**Route:** `/locations`
**Access:** All authenticated users
**API:** `GET /locations`, `POST /locations`, `PUT /locations/{id}`, `DELETE /locations/{id}`

The locations page displays a searchable table with:
- Location name
- Building
- Floor
- Inventory navigation link
- Actions column for manager/admin users

The search field matches location name, building, floor, and description.

### Staff behavior

Staff can view and search locations and use the View Inventory link to navigate to `/items?location_id={id}`. Staff do not see location-management controls.

### Manager/admin behavior

Managers and administrators can:
- Create a location.
- Edit an existing location.
- Delete an unused location.

Create/edit fields:
- Location name (required, maximum 100 characters)
- Building (required, maximum 100 characters)
- Floor (required, maximum 30 characters)
- Description (optional, maximum 500 characters)

The form is displayed in a modal. The page displays success and error messages.

The API prevents deletion when any inventory record references the location, including soft-deleted inventory records. Such a request returns 409 and the UI displays the error.

## 11. Inventory Reports

**Route:** `/reports`
**Access:** Authenticated
**API:** `GET /items`, `GET /locations`, `GET /reports/low-stock`

The reports page displays:
- Total inventory items
- Total low-stock items
- Total storage locations
- Low-stock counts grouped by location
- Low-stock inventory details with navigation to item records

The page retrieves all low-stock records by requesting the report endpoint in pages of up to 200 records until all results are loaded. The requests for inventory total, locations, and low-stock data are coordinated using `Promise.all`.

A page-level error is shown if report data cannot be loaded.

## 12. User Management

**Route:** `/users`
**Access:** Admin
**API:** `GET /users`, `POST /users`, `PUT /users/{id}`, `PATCH /users/{id}/status`

The user-management page provides:
- Search by username, role, and active/inactive status.
- List of user accounts.
- Create-user modal with username, password, and role.
- Edit-user modal for username and role.
- Activate/deactivate account action with confirmation.
- Success and error messages.

Available roles are `staff`, `manager`, and `admin`. The backend prevents an administrator from deactivating their own account and prevents deactivation or demotion of the last active administrator.

The route is protected in the frontend for administrators, and the API independently requires the admin role.

## 13. Account Settings

Account Settings is presented as a modal from the application shell; it is not a standalone route.

**API:** `GET /users/me`, `PUT /users/me/password`

The modal displays the current user's profile information and provides a password-change form.

The password form includes:
- Current password
- New password
- Confirm new password
- Show/hide controls for the password fields

Client-side validation checks that all fields are completed, the new password is at least 8 characters, the new passwords match, and the new password differs from the current password. The API validates the current password and enforces the minimum new-password length.

## 14. Shared API client and request behavior

The shared client is `src/api/api.js` and uses Axios.

- Base URL: `VITE_API_BASE_URL`; defaults to `/api/v1`.
- JSON request and response headers are configured centrally.
- Request timeout is 15 seconds.
- Bearer token is read from `sessionStorage` and attached to authenticated requests.
- API errors are normalized into a status, detail/message, and optional validation-field errors.
- A 401 response from a non-login request clears the token and redirects to the expired-session login URL.
- A 403 response does not clear the session.
- 422 response detail arrays are exposed to the UI as field errors.
- Requests that support cancellation accept an `AbortSignal`.
- The Vite development server proxies `/api` to `http://localhost:8000`.

## 15. Current UI limitations and implementation notes

The following describe the current source and should not be interpreted as future requirements:

- The login page does not have a show/hide password control and does not explicitly clear the password after a failed login.
- Dashboard panels do not load independently; a failed request can cause the page-level dashboard error state.
- Dashboard retry behavior is not implemented.
- Inventory uses a generic empty-results message and has no dedicated retry control.
- Inventory SKU links navigate to item detail; the full row is not clickable.
- Deleted Items displays up to the first 200 records and does not expose pagination controls.
- Item detail history displays user ID rather than username and does not display previous quantity, although the API returns both values.
- The UI uses Axios rather than Fetch.
- Account Settings is a modal, not a route.
- Locations can be managed by managers and administrators.
- User Management is a routed admin screen.
- There is no self-registration or password-reset workflow.
- There is no real-time update or offline mode.

## Changelog

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-10-19 | Initial versioned UI specification. |
| 1.1 | 2026-11-08 | Documented soft-delete/restore, Deleted Items, deletion metadata/history visibility, dashboard deleted count, and current route/navigation scope. |
| 1.2 | 2026-11-09 | Updated route table, location-management permissions and modal, reports screen, admin user-management route, account-settings modal, Axios client, actual dashboard/inventory/deleted-item behavior, and current UI limitations to match the uploaded frontend source. |
| 1.3 | 2026-11-09 | Re-audited against the newest uploaded project source. Confirmed the documented routes, role gating, page workflows, pagination behavior, history display, dashboard requests, and account settings match the current React implementation. |
