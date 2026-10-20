# WhatsInStock

Spec-first inventory tracker: React frontend, FastAPI backend, SQLite. Roles `staff < manager < admin`.

## MVP status

| Area | Status |
|---|---|
| UI Spec v1.0 / API Spec v1.1 | Done — [docs/specs/](docs/specs/) |
| Process: MVP, Definition of Done, sprints | Done — [docs/process.md](docs/process.md) |
| Spec contract test suite + CI gate | Sprint 2 |
| FastAPI backend (`/api/v1`, JWT, items, adjust, history) | Not started (backend collaborator) |
| Frontend to spec (login, dashboard, items, detail, forms) | Inherited prototype in [`Front End/`](Front%20End/WhatsInStock/) — not spec-compliant; rebuild/refactor decision after Sprint 2 gap report |
| Locations / users management | Deferred (API read-only `GET /locations`; users seeded) |

## Start here

| Want to… | Go to |
|---|---|
| Know what the frontend must do | [docs/specs/ui-spec.md](docs/specs/ui-spec.md) |
| Know what the backend must do | [docs/specs/api-spec.md](docs/specs/api-spec.md) |
| Know when a PR is done | [docs/process.md](docs/process.md#definition-of-done) |
| Run the inherited prototype | `cd "Front End/WhatsInStock" && npm install && node server.js` → http://localhost:3000; React client: `cd client && npm install && npm run dev` |

## Quick verification

```bash
# Sprint 2 target — not wired yet
npm test            # spec contract tests (UI + API) against the spec mock
```

Specs are versioned Markdown in [`docs/specs/`](docs/specs/). A spec change counts only when it lands there via PR with a Changelog row; the Google Docs are drafting space.
