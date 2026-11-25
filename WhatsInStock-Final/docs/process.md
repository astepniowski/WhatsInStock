# Process: MVP, Definition of Done, Sprints

Working agreement for WhatsInStock. The specs in [`specs/`](specs/) say *what* we build; this page says *when it counts as done* and *how we run the work*.

## MVP

The MVP is the smallest product that lets a signed-in user manage stock end to end. Derived from [API Spec §4](specs/api-spec.md#4-limitations-and-scoping) and the [UI Spec route table](specs/ui-spec.md#screens-and-route-table).

| Capability | Frontend | Backend |
|---|---|---|
| Sign in with username/password, 24h JWT, role-aware UI | `/login`, AppShell, ProtectedRoute, RequireRole | `POST /auth/login`, `GET /auth/me` |
| Dashboard: totals + low-stock summary | `/` | `GET /items?limit=1`, `GET /reports/low-stock`, `GET /locations` |
| Browse, search, filter, paginate items | `/items` | `GET /items` with `search`, `location_id`, `below_reorder`, `limit`, `offset` |
| Create / edit item details (manager+) | `/items/new`, `/items/:id/edit` | `POST /items`, `PATCH /items/{id}` |
| View item, adjust stock with reason, see history | `/items/:id` | `GET /items/{id}`, `POST /items/{id}/adjust`, `GET /items/{id}/history` |
| Delete item (manager+), history kept | `/items/:id` | `DELETE /items/{id}` |
| Locations as read-only filter data | dropdowns / filters | `GET /locations` (seeded) |

**Deferred (not MVP):** location and user management screens, recent-activity feed, server-side sorting, real-time updates, dark mode, password reset, rate limiting, refresh tokens.

## Definition of Done

A change is done when **all** of the following hold. Merged from [API Spec §5](specs/api-spec.md#5-security-testing-and-the-definition-of-done) and the UI spec per-screen **States** tables.

**Any PR**
- [ ] Implements a specific spec section and names it in the PR description (spec file + version).
- [ ] Automated test suite passes locally and in CI (unit + spec contract tests). No skipped tests without a linked issue.
- [ ] Reviewed by an AI reviewer (Claude / GPT) for bugs and security issues, and manually by another collaborator.
- [ ] No secrets, databases, or dependency folders committed.

**Frontend PR (UI spec)**
- [ ] Every row of the screen's **States** table is implemented and has a test.
- [ ] Accessibility items for the screen are met (labels tied to inputs, keyboard reachable, `aria-live` / `aria-describedby` where specified).
- [ ] All API calls go through `api.js`; no direct Axios/fetch in screens.
- [ ] Token lives in context + `sessionStorage` only.

**Backend PR (API spec)**
- [ ] Status codes and `{detail}` error shape match the Response Table.
- [ ] Role enforced via `require_role()` dependency; 401 vs 403 behave as specified.
- [ ] Pydantic validation on all bodies; bounded query params.
- [ ] Security checklist in API Spec §5 covered by tests (JWT expiry, bcrypt hashing, generic login error, parameterized queries, CORS).

**Spec change**
- [ ] Markdown in `docs/specs/` updated in the same PR, version bumped, Changelog row added.

## How we work

- **Cadence:** 1-week sprints. Planning at the start of the week, review + retro at the end.
- **Ownership:** Aidan — frontend, test infrastructure, CI. Backend collaborator — FastAPI service.
- **Branching:** `main` is always green. Feature branches → PR → CI must pass → review → squash-merge. No direct pushes to `main`.
- **Specs first:** behaviour is agreed in `docs/specs/` before it is built. Google Docs are drafting space only.
- **Tests enforce the spec:** the contract test suite (coming) is the integration gate for both sides. A backend that passes it integrates with a frontend that passes it.

## Sprint plan

Dates to be filled in.

| Sprint | Dates | Goal | Exit criteria |
|---|---|---|---|
| 1 | TBD | Specs in repo, README + process, repo hygiene | This page merged; specs versioned; `node_modules` and `.db` untracked |
| 2 | TBD | Spec-driven contract test suite + CI | Suite green against a spec mock; CI required on PRs; gap report for inherited frontend |
| 3 | TBD | Frontend foundation | `api.js`, auth flow, AppShell, routing, Dashboard passing their state tests |
| 4 | TBD | Items list + Item form | `/items`, `/items/new`, `/items/:id/edit` passing |
| 5 | TBD | Item detail + integration | `/items/:id` adjust + history passing; backend contract tests green against real FastAPI |
| — | parallel | Backend (collaborator) | FastAPI service passes the contract suite |
