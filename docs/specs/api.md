# Spec: API (§13)

> Part of the DevBox.ai spec. Read [`SPEC.md`](../SPEC.md) first: it holds the product summary, the constraints every change must respect, and the index of all spec files. Section numbers are shared across the spec files and never change, so a reference such as `SPEC.md` §13 points here.

---

## 13. API

All routes under `/api/v1`. Errors: 422 with FastAPI's default body; otherwise `{ "detail": "..." }` (401, 403, 404, 409, 429). Non-owners get **404** for another provider's unpublished app or release (no existence leak) and **403** for writes on a published app they do not own.

### 13.1 M0

| Endpoint | Who | Purpose |
|---|---|---|
| `GET /health` | anyone | `{ "status": "ok" }` |
| `GET /categories` | anyone | `[{ id, title, blurb, app_count }]` — `app_count` counts published apps only (FR-14) |
| `GET /apps?q=&category=&tag=&sort=&page=&page_size=` | anyone | `{ items: [AppSummary], total, page, page_size }`, published only |
| `GET /apps/{slug}` | anyone | `AppDetail`; 404 unless published, or caller is provider or admin |
| `GET /auth/github/login?next=` | anyone | Redirect to GitHub and set the state binding cookie (SEC-4, D-20); 503 when the server has no GitHub OAuth credentials |
| `GET /auth/github/callback` | anyone | Complete sign-in, set cookie, redirect to `next`; if sign-in does not complete, no session cookie and a redirect with `sign_in=failed` (D-19): to `next` when the state was known (expired, cancelled on GitHub, GitHub error), to `/` when it was missing, unknown, or not bound to this browser (D-20) |
| `POST /auth/logout` | signed in | End session → 204 |
| `GET /me` | signed in | `{ handle, display_name, is_admin, csrf_token }`; 401 when signed out |
| `GET /me/apps` | signed in | Own apps, all statuses |
| `POST /apps` | signed in | Create draft → 201 |
| `PATCH /apps/{slug}` | provider | Update fields |
| `POST /apps/{slug}/publish` · `/unpublish` | provider | Status change; 409 if not allowed |
| `DELETE /apps/{slug}` | provider | Drafts only, else 409 |
| `POST /apps/{slug}/reports` | signed in | FR-16 → 201; 409 if an open report exists |
| `GET /admin/reports?status=` | admin | FR-17 |
| `POST /admin/reports/{id}/resolve` | admin | `{ resolution }` |
| `POST /admin/apps/{slug}/takedown` | admin | `{ reason }` |
| `POST /admin/apps/{slug}/restore` | admin | Back to `unpublished` |
| `GET /admin/audit?…` | admin | FR-20 |

### 13.2 M1

| Endpoint | Who | Purpose |
|---|---|---|
| `POST /apps/{slug}/releases` | provider | FR-30 → 202 |
| `GET /apps/{slug}/releases` | anyone (ready only) / provider (all) | List |
| `GET /releases/{id}` | as above | Detail, scan summary, status |
| `POST /releases/{id}/withdraw` | provider, admin | `{ reason }` |
| `GET /releases/{id}/bundle` | anyone | FR-50 |
| `POST /manifests/validate` | signed in | Validate a manifest without creating a release (editor feedback) |
| `GET /apps/{slug}/verify/start` | signed in | Step-up OAuth for verification (FR-42) |
| `GET /auth/github/callback` | — | Handles `purpose=verify` as well |
| `GET /admin/releases?status=awaiting_approval` | admin | FR-34 |
| `POST /admin/releases/{id}/approve` · `/reject` | admin | FR-34 |
| `GET /me/export` | signed in | FR-40 |
| `DELETE /me` | signed in | FR-41; requires a session younger than 10 minutes |

**Licence check (FR-48).** `AppDetail`, each item of `GET /me/apps` and each item of `GET /admin/releases` gain `license_check: { result, declared_license, detected_license, checked_at } | null` — the latest `license_checks` row for the app, `null` before the first check or for listings not on GitHub. The field is present only when the caller is the app's provider or an admin (`GET /admin/releases` is admin-only already); for everyone else, signed in or not, it is absent from the response. No new endpoint. Cross-tenant tests cover both cases (SEC-9).

### 13.3 Reserved for M2 / M3

Instance, deployment-target, plan and demo-admin endpoints are sketched in proposed changes `003` and `004`. No route under `/instances`, `/deployment-targets` or `/plans` is built before those changes are accepted.
