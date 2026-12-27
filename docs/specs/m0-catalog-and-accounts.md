# Spec: M0 — Catalog and accounts (§7)

> Part of the DevBox.ai spec. Read [`SPEC.md`](../SPEC.md) first: it holds the product summary, the constraints every change must respect, and the index of all spec files. Section numbers are shared across the spec files and never change, so a reference such as `SPEC.md` §7 points here.

---

## 7. M0 — Catalog and accounts

> Change [`001`](../changes/001-m0-catalog-and-accounts/) — accepted, being built.

**Goal:** a visitor can browse and search the catalog; a signed-in provider can register, edit, publish and unpublish a listing; an admin can take it down; every write is audited. Runs locally and in a dev environment only. Not launched publicly.

### 7.1 Scope

**In:** sidebar portal; browse, search, filter, app detail; GitHub sign-in and sign-out; provider listing management; reports; admin takedown, restore and report queue; audit log; Postgres with migrations; CI with every gate; `README.md` from clone to running stack.

**Out:** releases, manifests, bundles, verification (M1); account deletion and data export (M1, before launch); demos (M2); private instances and cloud connections (M3); ratings, screenshots upload, organisations, further sign-in providers, email notifications, a public deployment.

### 7.2 Functional requirements

| ID | Requirement |
|---|---|
| FR-1 | Every page shows the left sidebar: Home, Marketplace, Categories; when signed in, Provider (My apps, Register an app); Admin for admins. "My instances" is not shown until M2 (D-9). |
| FR-2 | `/apps` lists **published** apps as cards: name, summary, category, tech tags, provider handle, and the listing badge (community / verified). |
| FR-3 | Search by text (`q`) over name, summary, description and tags; filter by category and by tech tag; filters combine with AND and are reflected in the URL. |
| FR-4 | Results are paginated (default 24, max 100 per page) and sorted by most recently published (default) or by name. |
| FR-5 | `/apps/:slug` shows: name, summary, description (Markdown rendered per SEC-7), category, tags, licence (SPDX id, linked to the SPDX page), source repository link, homepage link, provider handle, listing badge, last updated. Apps that are not published return 404 to everyone except their provider and admins. |
| FR-6 | **Sign in with GitHub**, requesting no OAuth scopes. First sign-in creates a user from the public profile: GitHub id, handle, display name, avatar URL (stored, not rendered — avatars display as initials, PRIV-4). The access token is discarded after the profile call (SEC-15). Handle and display name are refreshed at each sign-in. |
| FR-7 | Sign-out ends the server-side session and clears the cookie. |
| FR-8 | Any signed-in user can register an app: slug, name (≤ 80), summary (≤ 140), description (Markdown, ≤ 20 000), category, up to 10 tech tags, licence (SPDX id from the OSI-approved list, bundled as data and updated by a script), source repository URL (`https`, public), optional homepage URL (`https`). New apps are **drafts** and **community listings** (Q38). |
| FR-9 | Slugs are unique, lowercase, 3–40 characters, `[a-z0-9-]`, not starting or ending with `-`, no `--`, and not reserved (`new`, `admin`, `api`, `me`, `apps`, `provider`, `auth`, `docs`, `health`, `instances`, `releases`, `demo`, `devbox`, …). A slug cannot change after first publish. |
| FR-10 | A provider sees all their own apps at `/provider/apps` with status `draft`, `published`, `unpublished` or `taken_down`. |
| FR-11 | A provider can edit, publish and unpublish their own apps, and delete an app only while it is a draft. A provider cannot modify another provider's app. Publishing requires every field FR-8 marks as required. |
| FR-12 | An admin can take down any non-draft app with a required reason (10–500 chars); the provider sees the status and reason. Only an admin can restore, which returns the app to `unpublished`. |
| FR-13 | Every write records an audit event (SEC-10): actor, action, target type and id, timestamp, request id, changed fields (old and new values, excluding description bodies — a hash is stored instead). IP and user agent go to `audit_event_context` (PRIV-3). Actions: `user.sign_in`, `user.sign_out`, `app.create`, `app.update`, `app.publish`, `app.unpublish`, `app.delete`, `app.takedown`, `app.restore`, `report.create`, `report.resolve`, `admin.grant`, `admin.revoke`. |
| FR-14 | Categories come from `GET /api/v1/categories`; the frontend has no hard-coded list. Each category includes `app_count`, the number of **published** apps in it (drafts, unpublished and taken-down apps are never counted, so the count leaks nothing). |
| FR-15 | OpenAPI docs at `/docs` in development only; disabled when `ENVIRONMENT=production`. |
| FR-16 | **Report a listing.** A signed-in user can report a published app with a reason (`not_open_source`, `impersonation`, `malicious`, `broken_links`, `other`) and optional details (≤ 1 000). One open report per user per app. The reporter sees "Thanks, an administrator will review this." |
| FR-17 | Admins see open reports at `/admin/reports`, newest first, and resolve each as `dismissed` or `actioned` (with a link to the takedown). |
| FR-18 | Every card and detail page shows "Community listing" with the notice text from §6.4. (In M1, verified apps show "Maintainer-verified" instead.) |
| FR-19 | Admin rights are granted and revoked only by an operator command (`uv run python -m app.cli admin grant <github-handle>`), never through the API. The command writes an `admin.grant` audit event with actor `system`. Running it against anything other than a local or dev database needs the owner's approval (`AGENTS.md`). |
| FR-20 | `GET /api/v1/admin/audit` lists audit events with filters (`target_type`, `target_id`, `actor_id`, `action`, date range), paginated; the admin page shows them in a table. |
| FR-21 | **Home page** (`/`, mockup D: `docs/mockups/home-d-mix-a-c.html`). Sections in this order, copy from §6.4: (1) heading, body, a large centred search box that opens `/apps?q=…`, and the published-app count (`total` from `GET /apps`); (2) **How it works**: three steps in the brand series colours Sea Green, Marigold, Coral, each with a text status (UX-8) that follows the milestone — step 1 "Available now" from M0; step 3 "Planned" in M0 and "Available now" from M1, with its copy naming cloud deployment as planned until M3; step 2 "Planned" until M2; (3) **Browse by category**: every category as a tile with its `app_count`, linking to `/categories/:id`, plus "All categories" → `/categories`; (4) **Recently published**: the three most recently published apps as cards (FR-2, FR-18), plus "See all apps" → `/apps`; (5) the **provider panel** with "Register an app" → `/provider/apps/new`, shown to everyone — signed-out visitors go through sign-in (FR-6, `next=` the form) and land on the form. Sections 1, 3 and 4 have loading, empty and error states (UX-3); with no published apps, section 4 shows "No apps have been published yet." |
| FR-22 | **Categories page** (`/categories`): every category with title, blurb and `app_count`, in `sort_order`, each linking to `/categories/:id`. The sidebar's Categories item (FR-1) links here. |

### 7.3 Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | Authorisation on the server for every request; owned-data access only through owner-scoped service functions (SEC-8). |
| NFR-2 | Sessions per SEC-2. |
| NFR-3 | CSRF per SEC-3. |
| NFR-4 | Rate limits per SEC-5. |
| NFR-5 | Security headers per SEC-6. |
| NFR-6 | Every request and response body declared with Pydantic models; frontend types generated from the OpenAPI schema; a CI step fails if the generated client is out of date. |
| NFR-7 | Every schema change is an Alembic migration; CI checks that models and migrations agree (`alembic check`) and that `upgrade` then `downgrade -1` then `upgrade` succeeds. |
| NFR-8 | No secrets in the repo; configuration via environment; `.env.example` documents every variable with a dummy value. |
| NFR-9 | Tests: every endpoint has API tests including permission and cross-tenant cases (SEC-9); key UI flows covered by Playwright; all gates in `TECH_STACK.md` §7 pass in CI. Backend line coverage ≥ 85 % on `services/` and `auth/`. |
| NFR-10 | Accessibility and responsiveness per UX-1, UX-6, UX-7. |
| NFR-11 | `GET /apps` responds in under 300 ms at p95 with 10 000 apps (local benchmark script committed). |
| NFR-12 | Local stack starts with `docker compose up -d` plus one command per side; no paid services. |
| NFR-13 | Structured JSON logs with a request id on every line, returned as `X-Request-Id` (SEC-11). |

### 7.4 Acceptance

M0 is done when, on a fresh clone, following only `README.md`:

1. Postgres, backend and frontend start; migrations apply; seed categories load.
2. A visitor browses `/apps`, searches, filters by category and tag, and opens a detail page.
3. Signing in with GitHub creates a user; the Provider section appears.
4. The user registers an app (draft), sees it under My apps, publishes it, and it appears in the marketplace with the "Community listing" badge.
5. A second user cannot edit, publish or delete it (API 403/404; UI offers no action), and can report it.
6. An operator grants admin with the CLI; the admin sees the report, takes the app down with a reason; it disappears from the marketplace; the provider sees the reason.
7. The audit log shows every step above, without IPs in `audit_events`.
8. axe reports no serious or critical violations on any M0 page in either theme.
9. CI is green on the pull request that completes M0.
