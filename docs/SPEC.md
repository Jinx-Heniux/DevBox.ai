# Spec: DevBox.ai — M0, Catalog and accounts

> Companion to [`INTENT.md`](./INTENT.md) (why), [`TECH_STACK.md`](./TECH_STACK.md) (with what) and [`SECURITY.md`](./SECURITY.md) (what we protect). This file says **what M0 does and how it is built**. Visual rules come from the project `brand` skill (`.claude/skills/brand`).
>
> Status: **Draft, 2026-12-12** — rewritten for the real-product intent (`PROMPT_LOG.md` #015). Replaces the earlier box-shell spec. Awaiting owner review before scaffolding.
>
> M0 is fully specified. Later milestones appear only where the M0 data model or API must leave room for them (§3.3, §4.3).

---

## 1. Scope

### In

- Portal SPA with the left sidebar: Home, Marketplace (browse, search, filter), App detail.
- Sign-in with GitHub; sign-out; current-user session.
- Providers register app listings, edit them, publish and unpublish them, and see their own listings (including drafts).
- Admins take down a listing, with a reason.
- Audit log of every write.
- Postgres with migrations; CI with lint, type checks, tests and security checks.
- `README.md` from clone to running stack.

### Out (later milestones)

Releases, manifests and self-host bundles (M1) · public demo instances (M2) · private instances and cloud connections (M3) · upgrades, backups, metrics (M4) · reports from users, ratings, screenshots upload, organisations · further sign-in providers · a public deployment of DevBox itself.

---

## 2. Requirements

IDs are stable so they can be cited in commits and reviews.

### 2.1 Functional

| ID | Requirement |
|---|---|
| FR-1 | Every page shows the left sidebar: Home, Marketplace, Categories, and — when signed in — Provider (My apps, Register an app); Admin for admins. |
| FR-2 | `/apps` lists **published** apps as cards: name, summary, category, tech tags, provider handle. |
| FR-3 | Search by text (`q`) over name, summary, description and tags; filter by category and by tech tag; filters combine with AND and are reflected in the URL. |
| FR-4 | Results are paginated (default 24 per page) and sorted by most recently published, or by name. |
| FR-5 | `/apps/:slug` shows the app detail: name, summary, description (Markdown, sanitised), category, tags, licence, source repository link, homepage link, provider, last updated. Unpublished or taken-down apps return not found to everyone except their provider and admins. |
| FR-6 | **Sign in with GitHub.** First sign-in creates a user from the GitHub profile (id, handle, display name, avatar URL, email if granted). |
| FR-7 | Sign-out ends the server-side session. |
| FR-8 | Any signed-in user can register an app: slug, name, summary (≤ 140 chars), description (Markdown, ≤ 20 000 chars), category, up to 10 tech tags, licence (SPDX id from the OSI-approved list), source repository URL (https), optional homepage URL. New apps start as **draft**. |
| FR-9 | Slugs are unique, lowercase, 3–40 characters, `[a-z0-9-]`, not starting or ending with `-`, and not on a reserved list (`new`, `admin`, `api`, `me`, …). A slug cannot be changed after first publish. |
| FR-10 | A provider sees all their own apps at `/provider/apps`, with status `draft`, `published`, `unpublished` or `taken_down`. |
| FR-11 | A provider can edit, publish and unpublish their own apps, and delete an app only while it is a draft. A provider cannot modify another provider's app. |
| FR-12 | An admin can take down any app with a required reason; the provider sees the status and the reason. Only an admin can reverse a takedown. |
| FR-13 | Every write (create, update, publish, unpublish, delete, takedown, restore, sign-in) records an audit event: actor, action, target, timestamp, request IP, and changed fields. |
| FR-14 | Categories come from `GET /api/v1/categories`; the frontend holds no hard-coded list. |
| FR-15 | OpenAPI docs at `/docs` in development. |

### 2.2 Non-functional

| ID | Requirement |
|---|---|
| NFR-1 | **Authorisation on the server** for every request; owned-data access only through owner-scoped service functions (`SECURITY.md` rules 2–3). |
| NFR-2 | Sessions: random opaque ID in an `HttpOnly`, `Secure` (except localhost), `SameSite=Lax` cookie; stored server-side; 14-day absolute expiry; rotated on sign-in. |
| NFR-3 | CSRF: state-changing requests require the `X-CSRF-Token` header matching the session's token. |
| NFR-4 | Rate limits on sign-in and write endpoints. |
| NFR-5 | Security headers: CSP, `X-Content-Type-Options`, `Referrer-Policy`, `Frame-Options: DENY`. |
| NFR-6 | Every request and response body declared with Pydantic models; frontend types generated from the OpenAPI schema. |
| NFR-7 | Every schema change is an Alembic migration. |
| NFR-8 | No secrets in the repo; configuration via environment; `.env.example` documents every variable. |
| NFR-9 | Tests: every endpoint has API tests, including permission and cross-tenant cases; key UI flows covered by Playwright. All gates in `TECH_STACK.md` §7 pass in CI. |
| NFR-10 | WCAG AA contrast in both themes; keyboard reachable with visible focus; no horizontal scroll down to 360px. |
| NFR-11 | Catalog list responds in under 300 ms at the 95th percentile with 10 000 apps (local benchmark). |
| NFR-12 | Local stack starts with `docker compose up -d` plus one command per side. Requires no paid services. |

### 2.3 Acceptance

M0 is done when, on a fresh clone, following only `README.md`:

1. Postgres, backend and frontend start; migrations apply; seed categories load.
2. A visitor browses `/apps`, searches, filters by category and tag, and opens a detail page.
3. Signing in with GitHub creates a user; the Provider section appears.
4. The user registers an app (draft), sees it under My apps, publishes it, and it appears in the marketplace.
5. A second user cannot edit, publish or delete it (API returns 403/404; UI offers no action).
6. An admin takes it down with a reason; it disappears from the marketplace; the provider sees the reason.
7. The audit log contains every step above.
8. CI is green on the pull request that completes M0.

---

## 3. Data model

### 3.1 M0 tables

| Table | Columns (main) |
|---|---|
| `users` | `id` (UUID), `github_id` (unique), `handle`, `display_name`, `avatar_url`, `email` (nullable), `is_admin`, `created_at`, `last_sign_in_at` |
| `sessions` | `id` (opaque, hashed at rest), `user_id`, `csrf_token`, `created_at`, `expires_at`, `ip`, `user_agent` |
| `categories` | `id` (slug, e.g. `dev-tools`), `title`, `blurb`, `sort_order` |
| `apps` | `id` (UUID), `slug` (unique), `provider_id` → users, `name`, `summary`, `description`, `category_id` → categories, `tags` (text[]), `license` (SPDX), `repo_url`, `homepage_url`, `status`, `takedown_reason`, `published_at`, `created_at`, `updated_at`; full-text search vector |
| `audit_events` | `id`, `actor_id` (nullable), `action`, `target_type`, `target_id`, `ip`, `changes` (JSONB), `created_at` — append-only |

App `status`: `draft → published ⇄ unpublished`; any non-draft `→ taken_down` (admin) `→ unpublished` (admin restore). Only drafts can be deleted.

### 3.2 Seed data

The eight categories from `INTENT.md` → "Categories and tech tags". No seeded apps in production; a development seed script creates sample apps for local work.

### 3.3 Reserved for later milestones (not built in M0)

So the M0 schema does not need reworking:

- **`releases`** (M1): `app_id`, `version`, `image_ref`, `image_digest`, `manifest` (JSONB, validated against `schemas/devbox.schema.json`), `scan_status`, `created_at`.
- **`instances`** (M2/M3): `id`, `release_id`, `owner_id` (null for public demos), `kind` (`public_demo` | `private`), `target_id`, `state`, `endpoint_url`, `expires_at`, `created_at`.
- **`deployment_targets`** (M3): `id`, `owner_id`, `kind` (`aws` | `azure` | `gcp` | …), federated-trust configuration, `created_at`. No long-lived credentials where federation exists.

**Instance state machine** (implemented in M2):

```text
requested → provisioning → running ⇄ stopping/stopped/starting
any non-terminal state → deleting → deleted
provisioning | starting | stopping → failed → (retry) | deleting
public demos: expires_at reached → deleting
```

---

## 4. API

All routes under `/api/v1`. Errors: 422 with FastAPI's default body; otherwise `{ "detail": "..." }`.

### 4.1 Public

| Endpoint | Response |
|---|---|
| `GET /health` | `{ "status": "ok" }` |
| `GET /categories` | `[{ id, title, blurb }]` |
| `GET /apps?q=&category=&tag=&sort=&page=&page_size=` | `{ items: [AppSummary], total, page, page_size }` — published only |
| `GET /apps/{slug}` | `AppDetail`; 404 unless published, or the caller is its provider or an admin |

### 4.2 Authenticated

| Endpoint | Who | Purpose |
|---|---|---|
| `GET /auth/github/login` | anyone | Redirect to GitHub (state parameter stored server-side) |
| `GET /auth/github/callback` | anyone | Complete sign-in, set session cookie, redirect to the SPA |
| `POST /auth/logout` | signed in | End session |
| `GET /me` | signed in | Current user, roles, CSRF token |
| `GET /me/apps` | signed in | Own apps, all statuses |
| `POST /apps` | signed in | Create draft (FR-8, FR-9) → 201 |
| `PATCH /apps/{slug}` | provider | Update fields |
| `POST /apps/{slug}/publish` · `/unpublish` | provider | Status change; 409 if not allowed from current status |
| `DELETE /apps/{slug}` | provider | Drafts only, else 409 |
| `POST /admin/apps/{slug}/takedown` | admin | `{ reason }` |
| `POST /admin/apps/{slug}/restore` | admin | Back to `unpublished` |
| `GET /admin/audit?target_id=&actor_id=&page=` | admin | Audit events |

Non-owners get **404** for another provider's unpublished app (no existence leak) and **403** for writes on a published app they do not own.

### 4.3 Reserved (shape sketched, not built)

M1: `POST /apps/{slug}/releases`, `GET /apps/{slug}/releases`, `GET /releases/{id}/bundle`. M2/M3: `POST /instances`, `GET /instances`, `GET /instances/{id}`, `POST /instances/{id}/start|stop|restart`, `DELETE /instances/{id}`, `GET /instances/{id}/logs`; `POST /deployment-targets`, `DELETE /deployment-targets/{id}`.

---

## 5. Frontend

### 5.1 Routes

| Path | Page | Guard |
|---|---|---|
| `/` | Home: what DevBox.ai is, search box, featured categories | — |
| `/apps` | Marketplace: search, filters, paginated cards | — |
| `/apps/:slug` | App detail | — |
| `/provider/apps` | My apps table | signed in |
| `/provider/apps/new` | Register an app | signed in |
| `/provider/apps/:slug/edit` | Edit, publish, unpublish, delete | signed in (server checks ownership) |
| `/admin` | Takedowns and audit log | admin |
| `/:pathMatch(.*)*` | Not found | — |

Sign-in is a link to `/api/v1/auth/github/login`; after the callback, the SPA loads `GET /me` into the Pinia session store.

### 5.2 Behaviour

- Filters and pagination live in the query string, so every view is shareable.
- Forms validate on the client for fast feedback, and display the server's 422 messages per field.
- Loading, empty and error states for every data view; a failed request offers **Try again**.
- After any write, the relevant list is refetched; no optimistic updates in M0.

---

## 6. Visual design

All values live as custom properties in `src/styles/tokens.css`; the component library is themed from them. Components never use a raw hex value.

**Type** — Google Fonts, one `<link>` with `preconnect` and `display=swap`.

| Token | Font | Fallback | Used for |
|---|---|---|---|
| `--font-sans` | Instrument Sans 400, 500, 600 | `system-ui, sans-serif` | Everything by default |
| `--font-serif` | Instrument Serif 400 italic | `Georgia, serif` | The tagline only |
| `--font-mono` | JetBrains Mono 400 | `ui-monospace, monospace` | Slugs, tags, licence ids, timestamps |

**Colour**

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` | `#F0F4F5` | `#04232E` | Page background |
| `--panel` | `#FFFFFF` | `#000000` | Sidebar, cards |
| `--ink` | `#073B4C` Midnight | `#CDD8DB` Sea Mist | Body text |
| `--ink-muted` | `#4A6B76` (5.2:1 on bg) | `#8FA3A9` (6.2:1 on bg) | Descriptions, labels |
| `--primary` | `#06D6A0` | `#06D6A0` | Primary button fill, active item tint |
| `--on-primary` | `#073B4C` | `#073B4C` | Text on primary (6.4:1) |
| `--primary-text` | `#037658` (5.1:1) | `#06D6A0` (8.7:1) | Sea Green used as text |
| `--secondary-text` | `#8A5C00` (5.3:1) | `#FFC145` (10.1:1) | Marigold used as text |
| `--tertiary-text` | `#B9330A` (5.4:1) | `#F78C6B` (6.9:1) | Coral used as text |
| `--info` | `#0C617D` | `#27BAEA` | Links, focus ring |
| `--alert` | `#C8113D` | `#F4809C` | Error text and error fills |

White text on Cerulean or Raspberry uses the darker fills `#0C617D` and `#C8113D` below 18.66px bold / 24px regular (brand values fail WCAG AA there). Dark mode follows `prefers-color-scheme`.

**App status badges** (Midnight text on fill): `published` Sea Green `#06D6A0` · `draft` Marigold `#FFC145` · `unpublished` Sea Mist `#CDD8DB` · `taken_down` Raspberry `#C8113D` with white text.

**Layout** — CSS grid `264px 1fr`, 16px gap and padding on `--bg`. Sidebar: sticky `--panel` card, 12px radius, wordmark "DevBox.ai" and tagline *Open-source apps, ready to run* in `--font-serif`. Main: `--panel` card, 12px radius, 32px padding. Below 768px the sidebar collapses to a top bar with a menu button. Spacing scale 4, 8, 12, 16, 24, 32, 48. No gradients, no shadows, no single-edge borders.

**Copy** — plain business English, short labels, no exclamation marks.

| Place | Text |
|---|---|
| Home heading | DevBox.ai |
| Home body | Find open-source apps, try them, and run your own. Free, always. |
| Empty search | No apps match these filters. · Clear filters |
| Sign in | Sign in with GitHub |
| Register | Register an app |
| Draft notice | This app is a draft. Only you can see it. |
| Takedown notice | This app was taken down by an administrator: *reason* |
| Not found | There is no app called `slug`. · Back to marketplace |
| Load error | Could not load apps. · Try again |

---

## 7. Build order

Each step is one reviewable pull request with its tests, and matches "Next up" in `STATUS.md`.

1. Decide the component library (`INTENT.md` question 30); install `uv`; register a GitHub OAuth app for development.
2. Repo skeleton: `compose.yaml` (Postgres), `.env.example`, CI workflow with all gates, `README.md` stub.
3. Backend skeleton: config, database session, Alembic, `GET /health`, test harness against Postgres.
4. Categories and apps tables, seed, public catalog endpoints with search and pagination.
5. Frontend skeleton: Vue + TS + Vite, router, Pinia, component library themed by `tokens.css`, generated API client, sidebar layout.
6. Marketplace and app detail pages; Playwright smoke test.
7. GitHub sign-in, sessions, CSRF, `GET /me`, session store.
8. Provider flows: register, edit, publish, unpublish, delete; cross-tenant tests.
9. Admin takedown/restore, audit log endpoint and page.
10. Security review of M0 against `SECURITY.md` T1–T4, T10, T11; README complete; acceptance list §2.3.

---

## 8. Traceability

| `INTENT.md` / `SECURITY.md` says | Covered by |
|---|---|
| Browse and search the catalog | FR-2 – FR-5 |
| Providers register and manage listings | FR-8 – FR-11 |
| Only open-source apps | FR-8 (OSI licence, repo URL required) |
| Admin / moderator role | FR-12 |
| Auditability | FR-13 |
| T1 account takeover | FR-6, NFR-2, NFR-4 |
| T2 cross-tenant access | NFR-1, NFR-9, §4.2 |
| T3 CSRF / XSS | NFR-3, NFR-5, FR-5 (sanitised Markdown) |
| T10 / T11 secrets and dependencies | NFR-8, `TECH_STACK.md` §7 |
| Room for releases and instances | §3.3, §4.3 |
