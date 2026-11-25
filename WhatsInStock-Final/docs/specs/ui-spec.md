# UI Spec v1.0

> **Version:** 1.0 · **Status:** source of truth for the frontend · **Last imported:** 2026-10-19
> **Working draft (Google Doc):** https://docs.google.com/document/d/1386CGgixnyO0slsHuyhAeKCtVVtZ_EahK8UbcecvPSs/edit
> **Companion:** [API Spec](./api-spec.md)
>
> Spec changes count only once they land in this file via a pull request. Record each change in the [Changelog](#changelog).

## 0) Overview

The UI component will serve as the functional frontend for the user to interact with. The UI should support all functionality that the API outlines, and allow the user to seamlessly interact with the functionality the product provides. The UI should be intuitive, modern, and have a consistent styling throughout the page.

**The Corresponding API documentation can be located at:**  [API documentation](./api-spec.md)

### Tech Stack

The required technologies to implement the UI are as follows:

- JavaScript
- Vite
- React Router
- React 18
- Axios

### Screens and Route Table

| **Route** | **Screen** | **Role** | **Purpose** |
| --- | --- | --- | --- |
| /login | Login | public | Authenticate |
| / | Dashboard | all | Stat cards and low-stock summary |
| /items | Items (Inventory) | all | Search, filter, paginate |
| /items/new | Item form | manager+ | Create item |
| /items/:id | Item detail | all | View item, adjust stock, see history |
| /items/:id/edit | Item form | manager+ | Edit item (details, not quantity) |
| /locations | Locations (deferred) | manager+ | Deferred: API exposes GET /locations read-only, no create/edit; names appear in filters instead |
| /users | Users (deferred) | admin | Deferred: no users endpoint in the API; accounts are seeded in the database |

## 1) Pages / Screens

The following section provides a detailed overview of each screen including what data it receives, its layout, its interactions, its states, and its validation requirements.

### Login

**Route:** /login

**Data: POST /auth/login, GET /auth/me**

**Access:** public. If a valid session already exists, redirect to /

**Layout:** Simple login screen that displays the logo and name of the product. A text box that accepts a username and password with the password representation being obscured: (****). A show / hide toggle should be available to show the user the password they have entered.  Credentials should be submitted using  **POST /auth/login** and all responses outlined within the [API documentation](./api-spec.md) should be considered. A submit button should be present on the page that allows the user to query the endpoint.

**Interactions:**

- Text box for username and password
- Submit button -> **POST /auth/login**
- On 200: store the token, call **GET /auth/me** to load the role, then redirect to the page originally requested or /

**Validation (client-side):**

Both fields are required for the submit button to be enabled. Show ‘required’ under an empty field to communicate this. No formatting rules beyond this - the API is authoritative in this aspect.

**States:**

| **State** | **What the user sees** |
| --- | --- |
| Default | Empty form, button enabled |
| Submitting | Button disabled with spinner(loading) inputs, read only |
| Auth Error | Red message below form, password cleared |
| Server Error | Red banner, form still editable |
| Session Expired (arrived via redirect) | Yellow notice: “Your session has expired. Please sign in again” |

**Accessibility:** labels tied to inputs, error message distinct and visible, submit button reachable with keyboard inputs.

**Security:** token kept in browser **sessionStorage,** never **localStorage.** No credential autofill suppression (enable password managers), password is never logged or echoed.

### Dashboard

**Route:** /

**Data: GET /reports/low-stock?limit=10, GET /items?limit=1, GET /locations**

*All three fetches run in parallel on component mount / page load*

**Access:** all

**Layout:** A navbar at the top that allows the user to switch between pages. The dashboard itself should be included in this page. The page should display the following information to the user:

- Total Inventory Items (total from GET /items?limit=1)
- Total Locations (length of GET /locations)
- Low Stock Items (total from GET /reports/low-stock; red when > 0)
- Quick Actions: ‘Manage inventory’ (-> /items), ‘View low stock’ (-> /items?below_reorder=true), ‘Add item’ (manager+ only, -> /items/new)
- Low stock table: up to 10 rows from GET /reports/low-stock?limit=10 (name, SKU, location, quantity / reorder point); row click -> /items/:id; “View all” link -> /items?below_reorder=true

**Interactions:**

- Navbar should allow users to switch between pages/views
- Quick action entries should redirect the user to its respective page /function

*The dashboard should remain read-only, inventory items should be updated / edited within the inventory page not the dashboard.*

**States:**

| **State** | **What the user sees** |
| --- | --- |
| Loading | Ghost loaders preview the layout. Each panel loads independently so one slow request does not block the page. |
| Loaded, no low stock | Low-stock panel shows a green empty state: “All items are above their reorder point.” |
| Loaded, no items at all | Stat cards show 0; the panel shows “No items yet” with an “Add your first item” button (manager+) |
| Partial failure | The failed panel shows an inline error with a Retry link; the rest of the page still renders |
| Full failure (API down) | Page-level error banner with a Retry button |

**Accessibility:** Page navigable with keyboard, alerts clearly distinct from the rest of the page.

**Security:** Only authenticated users can view the page. The client hides controls the user's role may not use; the API enforces permissions and returns 403 if a request is sent anyway.

### Items

**Route:** /items

**Data: GET /locations, GET /items** with query params mapped directly from the UI state: **(search, location_id, below_reorder, limit, offset)**

**Access:** all

**Layout:** A navbar at the top that allows the user to switch between pages. The inventory panel itself will be included in this list. A row of filter options is present below the navbar. Additionally, the following information will be displayed in a table where each entry contains the following:

- Item ID / SKU
- Item Name
- Quantity, with a red “Low” pill when quantity <= reorder_point
- Reorder Point
- Location (name, from GET /locations)
- Last Updated {timestamp}
- Created At {timestamp}

A button for creating a new item should be present within the header / filter row.

**Interactions:**

Users can navigate the table and filter the information using filter buttons. These buttons should allow the user to filter using the information in the section above. Additionally, users should be able to modify an item by selecting it (clicking it), which will bring them to a dedicated page that allows them to change its relevant information.

Users should be able to create a new item by interacting with a button. This button should redirect to route /items/new

Filters, page and page size live in the URL query string (?search=&location_id=&below_reorder=&limit=&offset=) so the list is bookmarkable and the back button works. Changing any filter resets offset to 0. The pagination footer shows “Showing 51–100 of 142” using total from the response, with previous / next buttons and a page-size selector (25 / 50 / 100). Clicking a row navigates to /items/:id.

**States:**

| **State** | **What the user sees** |
| --- | --- |
| Loading | Ghost loaders preview layout of the page. Each panel loads independently so one lagging component does not slow down the entire page. |
| Results | Results are populated into the table |
| No results, filters active | “No items match these filters” displayed. |
| No items present in database | “No inventory yet” displayed |
| Fetch Error | Error clearly displayed and differentiated from other elements. Retry button available to attempt to reload. |

**Accessibility:** Page navigable with keyboard, alerts clearly distinct from the rest of the page.

**Security:** Only authenticated users can view the page. The client hides controls the user's role may not use; the API enforces permissions and returns 403 if a request is sent anyway.

### Item Form (create)

**Route:** /items/new

**Data: GET /locations, POST /items**

**Access:** manager+

**Layout:** A form that allows the user to create a new item to be entered into the database. The following form entries should be presented to the user:

(*) = **Required for Submission**

- (*) SKU
- (*) Name
- (*) Location
- Starting Quantity (default 0)
- (*) Reorder Point

*reorder_point is part of the item schema in the API; GET /reports/low-stock returns items where quantity <= reorder_point.*

Additionally, a footer with the buttons to create or cancel should be present on this page.

**Interactions:**

- Text box for each attribute
- Create button -> POST /items; on 201 redirect to the new item's detail page /items/:id with toast “Item created”
- Cancel button -> redirects to /items

**Validation (client-side):**

SKU, Name, Location and Reorder Point are required; show “Required” under an empty field on submit. Starting Quantity and Reorder Point must be integers of 0 or more (“Must be 0 or more”). SKU is uppercased on blur. No further format rules: the API's Pydantic schema is authoritative, and a 422 is mapped back onto the fields.

**States:**

| **State** | **What the user sees** |
| --- | --- |
| Loading locations | Form rendered, Location dropdown shows “Loading…”, submit disabled |
| No locations exist | Location field shows “No locations yet”; submit disabled |
| Ready | Editable form, submit enabled once required fields are filled |
| Submitting | Button spinner, fields read-only |
| Field error (409 duplicate SKU, 404 location, 422) | Red message under the field, field outlined, first invalid field focused |
| Server error | Banner at the top, form intact |

**Accessibility:** labels tied to inputs, error message distinct and visible, submit button reachable with keyboard inputs.

**Security:** only authenticated manager+ users can reach the page; the client redirects lower roles and the API returns 403 if the request is sent anyway. Input is validated client-side only for usability; the Pydantic schema on the API is authoritative.

### Item Detail

**Route:** /items/:id

**Data:** GET /items/{id}, GET /items/{id}/history, POST /items/{id}/adjust, DELETE /items/{id}

*The item and the first page of history (limit 20) are fetched in parallel on mount. History loads more with a “Load more” button (offset += 20) rather than page numbers.*

**Access:** all. The Edit and Delete buttons are manager+ and are hidden for staff; the adjust panel is available to every role.

**Layout:** The page is split into a header, a stock summary card, an adjust panel and a history table.

- Header: item name as the page title, SKU in monospace beneath it, location name. Right side: Edit and Delete buttons (manager+). A back link returns to /items with the previous filters preserved.
- Stock summary card: large quantity number, reorder point beside it, a red “Low stock” pill when quantity <= reorder_point (“Out of stock” at 0), green “In stock” otherwise, and the last updated timestamp.
- Adjust stock panel (inline card, not a modal): Add / Remove radio toggle, integer amount (min 1), reason dropdown (received, sale, damaged, count_correction, transfer), optional note (200 chars), a live preview line “120 → 105”, and an Apply button.
- History table: When · Change · Reason · Note · By · Quantity after. Change shows +15 in green or −15 in red. Newest first.

**Interactions:**

- Apply -> POST /items/{id}/adjust with { delta: ±amount, reason, note }. The Add / Remove toggle sets the sign of delta; the user never types a negative number.
- On 200: update the summary card from the response, prepend a history row built from the response, reset amount and note, keep direction and reason, toast “Stock updated”.
- On 400 (would go negative): inline error under the amount field, “Only N in stock.” The form is not cleared.
- On 404: the item was deleted elsewhere; show the not-found state.
- Edit -> /items/:id/edit
- Delete -> confirm dialog “Delete {name}? Stock history will be kept.” Confirm -> DELETE /items/{id} -> navigate to /items with toast “Item deleted”. On error the dialog stays open and shows the message.
- Load more -> appends the next 20 history rows; hidden when fewer than 20 were returned.

**Validation (client-side):**

Amount is required and must be a positive integer; reason is required. If the direction is Remove and the amount exceeds the current quantity, show “Only N in stock” before submitting. The API check is still authoritative; this only saves a round trip.

**States:**

| **State** | **What the user sees** |
| --- | --- |
| Loading | Skeleton header and cards; adjust panel disabled |
| Loaded | Full page |
| Adjusting | Apply button spinner, inputs locked |
| Adjust rejected (400) | Inline error on the amount field, form intact |
| Item not found (404) | “This item doesn't exist or was deleted” with a link back to /items |
| History fetch failed | History panel shows a retry link; the rest of the page still works |
| Delete pending | Dialog button spinner |

**Accessibility:** the direction toggle is a radio group, the preview line is aria-live="polite", the history table has column headers, and errors are linked to their inputs with aria-describedby.

**Security:** only authenticated users can view the page. The client hides Edit and Delete for staff; the API enforces the manager role on PATCH and DELETE and returns 403 if it is bypassed. Two users adjusting the same item at once both succeed; each response carries the true new quantity, so the second user's card may differ from their preview. Acceptable for the MVP.

### Item Form (edit)

**Route:** /items/:id/edit

**Data:** GET /items/{id}, GET /locations, PATCH /items/{id}

**Access:** manager+. Staff reaching the URL directly are redirected to /items with a “You don't have permission” toast.

**Layout:** the same form component as Item Form (create), with these differences:

- Page title is the item name; the form is prefilled from GET /items/{id}.
- Quantity is displayed read-only with the note “Adjust stock from the item page”, linking to /items/:id. The API rejects quantity on PATCH with a 422.
- SKU remains editable; a 409 shows the duplicate-SKU error on the field.
- Footer buttons are Save and Cancel; Cancel returns to /items/:id.

**Interactions:**

- Save -> PATCH /items/{id} with only the fields that changed. On 200 navigate to /items/:id with toast “Item updated”.
- Cancel with unsaved changes -> confirm “Discard changes?”

**Validation (client-side):** same rules as the create form, minus quantity.

**States:**

| **State** | **What the user sees** |
| --- | --- |
| Loading | Form skeleton while the item and locations load |
| Item not found (404) | “This item doesn't exist or was deleted” with a link back to /items |
| Ready | Prefilled, editable form |
| Submitting | Save button spinner, fields read-only |
| Field error (409 / 422) | Red message under the field, field outlined |
| Server error | Banner at the top, form intact |

**Accessibility and Security:** as for Item Form (create).

### Locations (deferred)

**Route:** /locations

*Not built for the MVP. The API exposes GET /locations (read-only) and no endpoints for creating or editing locations; locations are seeded in the database. Location names appear in the Items filter bar and the item form dropdown instead. If the API later adds POST /locations, this screen becomes a simple list with an add form, manager+.*

### Users (deferred)

**Route:** /users

*Not built for the MVP. The API has no users endpoint; accounts are seeded in the database and GET /auth/me is the only user data the frontend sees. The route is reserved for a future admin screen.*

## 2) Shared Components

Components reused across screens, so each behaviour is implemented once:

- AppShell: navbar with links filtered by role (Dashboard, Items, plus Add item for manager+), user menu showing username and role, and Logout.
- ProtectedRoute: redirects to /login when there is no token, remembering the requested URL so login can return to it. RequireRole wraps manager+ routes and redirects to /items with a toast when the role is too low.
- DataTable: table with column headers, optional client-side sort on the current page, and a pagination footer wired to limit and offset.
- ItemForm: shared by /items/new and /items/:id/edit; takes a mode prop that controls the title, the quantity field and the submit handler.
- ConfirmDialog, Toast, EmptyState, LoadingSkeleton, ErrorBanner: one implementation each, used by every screen's states table above.
- LowStockPill: renders “Low stock” / “Out of stock” / “In stock” from quantity and reorder_point, with a text label so colour is never the only signal.

## 3) Auth Flow

1. User submits the login form -> POST /auth/login. The response contains access_token, token_type and expires_in (86400 seconds).
1. The token is stored in React context and mirrored to sessionStorage so a page refresh keeps the session. It is never written to localStorage.
1. Immediately after login, and on every app load with a stored token, call GET /auth/me to load id, username and role. The role drives which navbar links and buttons render.
1. The Axios instance attaches Authorization: Bearer {token} to every request.
1. An Axios response interceptor handles 401 globally: clear the token, redirect to /login with the “session expired” notice. A 403 is shown on the page that triggered it (“You don't have permission”) and does not log the user out.
1. Logout clears context and sessionStorage and navigates to /login. There is no server-side logout endpoint; the token simply stops being sent.
1. There is no refresh endpoint, so after 24 hours the next request returns 401 and step 5 applies.

## 4) API Client Conventions

- A single api.js module wraps Axios: base URL from VITE_API_URL (default http://localhost:8000/api/v1), JSON headers, the auth header, and error normalisation to { status, detail }.
- Every endpoint has a named function (getItems(params), getItem(id), createItem(body), updateItem(id, body), deleteItem(id), adjustItem(id, body), getItemHistory(id, params), getLocations(), getLowStock(params), login(body), me()). Screens never call Axios directly.
- 422 responses carry FastAPI's detail array; the client maps each entry's loc to the matching form field, and anything unmapped goes in the page banner.
- Errors other than 422 use detail as the user-facing message when it is a string, otherwise a generic “Something went wrong”.
- Timestamps arrive as ISO 8601 UTC and are displayed in local time as “Oct 2, 2026 3:30 PM”; the history table also shows a relative time (“12 min ago”).
- Searches cancel the previous in-flight request with an AbortController so a slow earlier response never overwrites a newer one. The locations list is cached for the session.
- List endpoints are paged with limit (default 50, max 200) and offset; the UI computes offset = (page − 1) × limit and reads total from the response.

## 5) Out of Scope

The following are consciously not part of the MVP frontend:

- Location and user management screens (no API support; see the deferred sections above).
- A dashboard recent-activity feed (the API has no cross-item adjustments endpoint).
- Server-side sorting of the items table (the API has no sort parameter); sorting is client-side on the current page only.
- Real-time updates, offline mode, mobile-specific layouts and dark mode.
- Password reset and self-registration (accounts are seeded).

## Changelog

| Version | Date | Change |
| --- | --- | --- |
| 1.0 | 2026-10-19 | Imported from the Google Doc working draft into the repo as the versioned source of truth. |
