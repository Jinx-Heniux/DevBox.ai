# Plan: change 001 — M0, catalog and accounts

> Companion to this change's [`INTENT.md`](./INTENT.md) (why) and [`SPEC.md`](../../SPEC.md) (what and how). This file says **in what order we build it, what can go wrong, and how we prove it works**. Progress is tracked in [`STATUS.md`](../../STATUS.md), not here.
>
> Status: **Draft, 2026-12-15** (`PROMPT_LOG.md` #027; preconditions finished and removed in #028). Split on 2026-12-22 (#037) from the joint M0 + M1 plan formerly at `docs/PLAN.md`; the M1 half is [`../002-m1-packaging-self-host/PLAN.md`](../002-m1-packaging-self-host/PLAN.md). Phase, step, risk (R*n*) and end-to-end test (E*n*) numbers are shared by both plans and never reused, so a reference such as "`PLAN.md` R7" stays unambiguous.

## Scope

This plan covers **M0 (catalog and accounts)**: phases 1–4, build steps 2–10. M1 (phases 5–7, steps 11–18) is in change 002. M2–M4 are design direction only and get their own plan once their open questions are answered.

Build steps are numbered 2–18 across M0 and M1; step 1, the preconditions, was finished on 2026-12-15 (#028). **One step = one pull request**, sized for one review sitting. Steps marked † touch a `SECURITY.md` §7 area and need a security note and owner sign-off.

**What waits on the owner.** Per `AGENTS.md`, rows marked [AD] or [P] and the open defaults in `SPEC.md` §16 are not built until confirmed. M0 has no unconfirmed blockers: FR-8's community-listing default rests on Q38, confirmed 2026-12-27; risk R1 in change 002 tracks the rest.

---

## 1. Files that change

Paths follow `TECH_STACK.md` §5 and `SPEC.md` §2.3. "New" means the file did not exist when this plan was written (2026-12-15, when the repo held only `AGENTS.md`, `docs/` and `.claude/`). What has been built since is tracked in `STATUS.md`. Files that M1 changes again are listed once more in change 002.

### 1.1 Repository root

| Path | Change | Phase | Requirements |
|---|---|---|---|
| `compose.yaml` | New — local Postgres | 1 | NFR-12 |
| `.env.example` | New — every variable with a dummy value; grows each phase | 1 → 4 | NFR-8 |
| `.gitignore` | New — `.env`, build output, caches, Playwright reports | 1 | NFR-8 |
| `.gitleaks.toml` | New — secret-scan config | 1 | SEC-12 |
| `.github/workflows/ci.yml` | New — every gate in `TECH_STACK.md` §7; Postgres service; e2e job added in phase 2 | 1, 2 | SEC-12, NFR-7, NFR-9 |
| `README.md` | New stub in phase 1; complete "clone to running stack" in phase 4 | 1, 4 | NFR-12, §7.4 |

### 1.2 Backend (`backend/`)

| Path | Change | Phase | Requirements |
|---|---|---|---|
| `pyproject.toml`, `uv.lock`, `.python-version` | New | 1 | `TECH_STACK.md` §3 |
| `app/main.py` | New — app factory, `/api/v1` router mount, middleware order, `/docs` off in production | 1 | FR-15 |
| `app/config.py` | New — `pydantic-settings`; environment flag (`development`, `test`, `production`) | 1 | NFR-8 |
| `app/logging.py` | New — JSON logs, request id, redaction filter | 1 | SEC-11, NFR-13 |
| `app/middleware/` | New — request id, security headers + CSP, CSRF/Origin check, rate limiting | 1, 3 | SEC-3, SEC-5, SEC-6 |
| `app/db/` | New — async engine, session, models per table in `SPEC.md` §12.1 | 1, 2 | NFR-7 |
| `migrations/` | New — Alembic env; one migration per step that changes schema | 1 → 4 | NFR-7 |
| `migrations/versions/*_roles_and_grants.py` | New — application role without `UPDATE`/`DELETE` on `audit_events` | 2 | §12.1 |
| `app/data/spdx_osi.json` | New — bundled OSI licence list. Seed categories are rows in the step-4 migration instead of a `categories.json`, so a later edit cannot change what an old migration inserts; category changes are new migrations | 2 | FR-8, FR-14 |
| `scripts/update_spdx.py` | New — refreshes the licence list | 2 | FR-8 |
| `scripts/bench_apps.py` | New — seeds 10 000 apps and measures `GET /apps` p95 | 2 | NFR-11 |
| `app/routers/health.py`, `catalog.py`, `apps.py`, `me.py`, `auth.py`, `reports.py`, `admin.py` | New | 1 → 4 | §13.1 |
| `app/schemas/` | New — Pydantic request/response models for every endpoint | 2 → 4 | NFR-6 |
| `app/services/` | New — owner-scoped data access: `catalog`, `apps`, `reports`, `audit` | 2 → 4 | SEC-8, NFR-1 |
| `app/auth/` | New — GitHub OAuth (with `httpx`, no OAuth library: D-18), PKCE + state bound to the browser (D-20), sessions, CSRF token, `current_user` / `require_admin` dependencies, 12-hour admin freshness | 3 | SEC-1, SEC-2, SEC-4, SEC-15, SEC-16 |
| `app/audit.py` | New — write audit event + context in the caller's transaction | 2 | SEC-10, FR-13, PRIV-3 |
| `app/cli.py` | New — `admin grant` / `admin revoke` | 4 | FR-19 |
| `app/github.py` | New — profile call | 3 | FR-6, SEC-15 |
| `tests/` | New — see §4 Proof | 1 → 4 | NFR-9 |

### 1.3 Frontend (`frontend/`)

| Path | Change | Phase | Requirements |
|---|---|---|---|
| `package.json`, `package-lock.json`, `tsconfig.json`, `vite.config.ts` | New | 2 | `TECH_STACK.md` §2 |
| `eslint.config.js`, `.prettierrc`, `.stylelintrc.json` | New — `vue/no-v-html` error; no hex outside `tokens.css` | 2 | SEC-7, §6 |
| `public/fonts/` | New — copy the five woff2 files already in `docs/mockups/fonts/` | 2 | D-2, PRIV-4 |
| `src/styles/tokens.css`, `src/styles/base.css` | New — tokens from `SPEC.md` §6.2, light and dark, focus ring, forced-colours outline | 2 | §6, UX-6, UX-9 |
| `src/main.ts`, `src/App.vue`, `src/layouts/` | New — sidebar layout, skip link, collapsing top bar below 768 px | 2 | FR-1, UX-6, UX-7 |
| `src/router/` | New — routes from `SPEC.md` §14.1, query-string state, guards | 2 → 4 | UX-2 |
| `src/api/` | New — generated `schema.d.ts` + `openapi-fetch` client with CSRF header | 2, 3 | NFR-6, SEC-3 |
| `src/stores/session.ts` | New — Pinia store loading `GET /me` | 3 | §14.2 |
| `src/components/markdown/` | New — `markdown-it` tokens → VNodes through an allowlist | 2 | SEC-7 |
| `src/components/` | New — app card, badges, status text, skeleton/empty/error states, toast region, confirm dialog, form error summary, external link | 2 → 4 | UX-3, UX-4, UX-5, UX-8, UX-11, UX-12 |
| `src/pages/` | New — Home, Categories, Marketplace, AppDetail, NotFound (phase 2); MyApps, AppForm (phase 3); admin Reports, Audit (phase 4) | 2 → 4 | FR-1 – FR-22 |
| `tests/` | New — Vitest unit tests | 2 → 4 | NFR-9 |
| `e2e/` | New — Playwright specs, axe fixture for both themes, fake GitHub fixture | 2 → 4 | UX-1, NFR-9 |

### 1.4 Documentation (updated in the same pull request as the change)

| File | When |
|---|---|
| `docs/STATUS.md` | End of every step |
| `docs/TECH_STACK.md` | When each Proposed dependency is installed (Authlib, declined in step 7a by D-18; `markdown-it`, gitleaks, `@axe-core/playwright`, stylelint, `openapi-typescript`, `openapi-fetch`); fix §6's pointer to `SPEC.md` §4 (the API is now §13) |
| `docs/SECURITY.md` | Phase 2 (DB roles); phase 3 (test-only fake OAuth, see risk R4) |
| `docs/SPEC.md` | Only if a requirement turns out wrong or silent — after asking the owner |
| `docs/PROMPT_LOG.md` | Every prompt |

---

## 2. Order of work

Phases run in sequence. The preconditions (step 1: `uv` installed, a development GitHub OAuth app registered, the PrimeVue CSP spike) were finished on 2026-12-15 (#028). Inside a phase, steps run in the listed order unless noted. A phase is finished when every step's pull request is approved by the owner and CI is green on `main`.

### Phase 1 — Foundations (steps 2–3)

| Step | PR | Contents |
|---|---|---|
| 2 † | Repo skeleton | `compose.yaml` (Postgres), `.env.example`, `.gitignore`, gitleaks config, CI workflow with lint, type, test, audit and secret-scan jobs (jobs for code that does not exist yet are added with that code), `README.md` stub |
| 3 | Backend skeleton | `config.py`, async DB session, Alembic, `GET /api/v1/health`, JSON logging with redaction and request id, security-header middleware, pytest harness against a real Postgres (one database per test session, a transaction per test) |

**Exit:** `docker compose up -d` plus `uv run uvicorn …` serves `/api/v1/health`; CI green with backend gates.

### Phase 2 — Public catalog (steps 4–6)

| Step | PR | Contents |
|---|---|---|
| 4 † | Catalog data and API | Tables `users`, `categories`, `apps` (with `listing_kind`, verification columns reserved, `search_vector` + GIN), `audit_events`, `audit_event_context`, `rate_limit_buckets`; separate migration and application DB roles with restricted grants on `audit_events`; seed categories; bundled SPDX list; `GET /categories` with `app_count`, `GET /apps` with search, filters, sort and pagination, `GET /apps/{slug}`; benchmark script (NFR-11) |
| 5 | Frontend skeleton | Vue + TS + Vite, router, Pinia, PrimeVue **4.5.5** unstyled (exact pin, D-1), the CSP style-hash allowlist (SEC-6) served by the backend, `tokens.css`, self-hosted fonts, generated API client with a CI drift check, sidebar layout, Playwright + axe in both themes, e2e job in CI against the composed stack |
| 6 | Browse pages | Home (FR-21, mockup D), Categories (FR-22), Marketplace with URL-held filters, App detail with the Markdown VNode renderer, Not found; loading, empty and error states. The Home "Register an app" button links to `/provider/apps/new`; the sign-in hop it needs arrives in phase 3 |

**Exit:** acceptance items §7.4 (1) and (2) work locally; axe clean on every page built so far.

### Phase 3 — Accounts and provider listings (steps 7–8)

Step 7 was split into 7a (backend) and 7b (frontend) on 2026-12-28 (#049, risk R15), one pull request each.

| Step | PR | Contents |
|---|---|---|
| 7a † | Sign-in, backend | `sessions`, `oauth_states` (migration 0004); GitHub OAuth with no scopes, state + PKCE, `next` limited to relative SPA paths, failed sign-in back to `next` with `sign_in=failed` (D-19); session cookie, rotation and expiry; CSRF token + `Origin` check in one `require_writer` dependency, with a test that every write route uses it; Postgres rate limiting; `GET /me`, `POST /auth/logout`; `user.sign_in` / `user.sign_out` audit events; `GET /apps/{slug}` sees the signed-in viewer (FR-5). GitHub calls with `httpx`, no OAuth library (D-18). Includes the test-only fake GitHub for pytest and the production refusal (SEC-17, risk R4) |
| 7b † | Sign-in, frontend | Pinia session store; sidebar sign-in button, Provider group and initials avatar; sign-out; "Sign-in did not complete" notice (D-19); the e2e fake GitHub server under `frontend/e2e/` and E5 |
| 8 † | Provider flows | `POST/PATCH/DELETE /apps`, publish and unpublish, `GET /me/apps`; slug rules and reserved list; field limits; status machine; audit events with description hashes; My apps, Register and Edit pages with UX-4 forms and UX-5 confirm dialogs (the Home page's "Register an app" link, FR-21, then resolves to the form instead of Not found); cross-tenant tests for every endpoint |

**Exit:** acceptance items §7.4 (3)–(5).

### Phase 4 — Moderation, audit and M0 close (steps 9–10)

| Step | PR | Contents |
|---|---|---|
| 9 † | Reports and admin | `app_reports`; report endpoint with its rate limit; `admin grant/revoke` CLI writing `admin.grant` / `admin.revoke` with actor `system`; takedown and restore; report queue and resolve; `GET /admin/audit` with filters; admin pages; admin session freshness (SEC-16) |
| 10 † | M0 review and acceptance | `security-review` on the M0 code against T1–T4, T10, T11; fixes as separate commits; `README.md` complete; full acceptance run of §7.4 on a fresh clone, recorded in the PR |

**Exit — M0 done** (the "done when" in this change's `INTENT.md` and `SPEC.md` §7.4, all nine items). `STATUS.md` moves to change 002 (M1).

---

## 3. Risks

R1 and R10 – R14 concern M1 and are in change 002.

| # | Risk | Effect | Likelihood | Mitigation |
|---|---|---|---|---|
| R2 | **PrimeVue style hashes drift, or 4.x stops getting fixes.** The spike (#028) showed PrimeVue injects `<style>` at runtime even unstyled; D-1 keeps `style-src` strict by allowing exactly three hashes, and pins 4.5.5 because 5.x is no longer MIT | A new component or version breaks styling under the CSP; an unpatched 4.x vulnerability | Medium | Exact version pin; an e2e test that fails on any CSP violation on every page (E1), so a changed hash fails CI instead of the page; `npm audit` in CI; if 4.x gets a high or critical advisory with no fix, revisit D-1 (Reka UI was the alternative considered) |
| R3 | **XSS through provider Markdown** | Session-riding attacks on admins and providers | Medium | VNode renderer with an allowlist, no `v-html` lint, CSP; a fixture of known XSS payloads in unit tests; renderer is the first file the M0 security review reads |
| R4 | **GitHub OAuth cannot run in CI e2e tests.** Real GitHub needs real accounts and secrets. `SPEC.md` is silent on how sign-in is tested | Sign-in flows untested end to end, or real credentials in CI | High | **Decided by the owner 2026-12-15 (#027, `SPEC.md` D-16, SEC-17):** a small fake GitHub OAuth/API server used only by tests, wired in by configuration that the app refuses to start with when `ENVIRONMENT=production`, plus a test that proves that refusal. The control is added to `SECURITY.md` in step 7 |
| R5 | **Cross-tenant leaks** (IDOR) in owner-scoped queries | Breaks S5, the core safety promise | Medium | SEC-8 import rule test (routers may not import models of owned tables); SEC-9 cross-tenant test for every owned-data endpoint; 404 vs 403 rules from `SPEC.md` §13 asserted explicitly |
| R6 | **Audit writes drift from data writes** | Gaps in the audit trail (rule 6) | Low | `audit.record()` takes the caller's session, so the event and the change commit together; a test per action fails the write when the audit insert fails and checks nothing persisted |
| R7 | **Two DB roles complicate migrations and tests** | Grants missing in CI or production, or tests passing as superuser | Medium | Migrations run as the owner role; the app and tests connect as the application role; a test asserts `UPDATE`/`DELETE` on `audit_events` is refused for that role |
| R8 | **Postgres-backed rate limiting is slow or racy** | Limits leak under concurrency; latency on writes | Low | Single upsert per check; concurrency test; revisit if Redis arrives in M2 (`SPEC.md` §15.2) |
| R9 | **NFR-11 search target** (p95 < 300 ms at 10 000 apps) missed | Slow marketplace | Low | GIN index on `search_vector`, generated column; benchmark script run in phase 2 and before M0 close |
| R15 | **Review load.** 13 of the 17 steps (2–18, across M0 and M1) are † and need owner sign-off | Throughput limited by review time | High | Keep PRs to one step; security note template in every PR; split a step if its diff passes one sitting |
| R16 | **Dependency or toolchain surprises** (Node 26 very new for some packages) | Setup delays | Low | `uv` 0.13.15 already installed (#028); pin Node in CI to the installed major; record versions in `TECH_STACK.md` on first install |

---

## 4. Proof

A step is done when its tests below exist and pass in CI, together with every quality gate in `TECH_STACK.md` §7 (lint, format, types, audit, gitleaks, `alembic check` and the upgrade → downgrade −1 → upgrade round trip, client drift check, coverage ≥ 85 % on `services/` and `auth/`). No test is skipped, weakened or deleted to make CI pass.

Backend tests run with pytest and httpx against a real Postgres. Pure-function tests (no database) are listed as **unit**; tests through the HTTP API with a database are listed as **API**. Frontend unit tests run with Vitest and Vue Test Utils. End-to-end tests run with Playwright against the composed stack, with axe checked on every page in both themes.

### 4.1 Unit and API tests — M0

| Area | Test | Kind | Requirements |
|---|---|---|---|
| Health | `GET /health` returns `{"status":"ok"}` | API | §13.1 |
| Config | `/docs` and `/openapi.json` are 404 when `ENVIRONMENT=production`; the app refuses to start in production with GitHub URLs other than the real ones | API, unit | FR-15, SEC-17 |
| Logging | Redaction removes `token`, `secret`, `password`, `authorization`, `cookie`, `code`, `state` keys and GitHub-token-shaped values; request bodies never logged; every line carries the request id; `X-Request-Id` returned | unit, API | SEC-11, NFR-13 |
| Headers | Every response has the exact CSP, `nosniff`, referrer policy, `X-Frame-Options: DENY`, permissions policy; HSTS only outside localhost | API | SEC-6 |
| Slugs | Valid and invalid slugs: length, charset, leading/trailing `-`, `--`, every reserved word; slug locked after first publish | unit, API | FR-9 |
| App fields | Limits on name, summary, description, tags; licence must be in the OSI list; `https` only for repo and homepage | unit, API | FR-8 |
| Status machine | Every allowed and forbidden transition of `draft → published ⇄ unpublished → taken_down → unpublished`; delete only for drafts (409 otherwise); publish requires all required fields | unit, API | FR-11, FR-12, §12.1 |
| Catalog | Only published apps listed; `q` matches name, summary, description and tags; category and tag filters combine with AND; sort by newest and name; page size default 24, max 100; `total` correct | API | FR-2 – FR-4 |
| Categories | `app_count` counts only published apps (a draft, unpublished and taken-down app in the category do not change it) | API | FR-14 |
| Detail visibility | Unpublished app is 404 to anonymous users and other users, 200 to its provider and admins | API | FR-5, §13 |
| Sign-in | State is single-use and expires after 10 minutes; PKCE verifier sent; `next` rejects absolute and protocol-relative URLs; first sign-in creates a user; handle and name refresh on later sign-ins; no scopes requested; access token never persisted or logged (DB and log scan after the flow) | API (fake GitHub) | FR-6, SEC-1, SEC-4, SEC-15, PRIV-1 |
| Sessions | 256-bit id stored only as SHA-256; cookie attributes per SEC-2 (localhost variant in dev); rotated on sign-in; idle 24 h and absolute 14 d expiry; deleted on sign-out | unit, API | SEC-2, FR-7 |
| CSRF | Every `POST`/`PATCH`/`PUT`/`DELETE` without the token, with a wrong token, or with a foreign `Origin` is refused | API | SEC-3 |
| Rate limits | Sign-in 10/min per IP, writes 60/min per user, reports 5/hour per user; 429 after the limit; counts shared across two app instances (same DB) | API | SEC-5 |
| **Cross-tenant** | For each owned-data endpoint (`PATCH`, publish, unpublish, `DELETE /apps/{slug}`, `GET /me/apps`, `GET /apps/{slug}` on drafts, report creation on own data): user B gets 404 where existence would leak and 403 otherwise, and nothing changes in the DB | API | SEC-9, NFR-9, S5 |
| Scoping rule | Router modules do not import owned-table models directly (static import check) | unit | SEC-8 |
| Audit | Every action in FR-13 writes one event in the same transaction; a forced audit failure rolls back the write; description changes store a hash; IP and user agent only in `audit_event_context`; the application role cannot `UPDATE` or `DELETE` `audit_events` | API | SEC-10, FR-13, PRIV-3 |
| Reports | Allowed reasons only; details ≤ 1 000; one open report per user per app (409); only published apps reportable | API | FR-16 |
| Admin | Report queue newest first; resolve as dismissed or actioned; takedown needs a 10–500 char reason; restore returns to `unpublished`; non-admins get 403; admin actions refused with a session older than 12 h | API | FR-12, FR-17, SEC-16 |
| Admin CLI | `admin grant` / `revoke` set the flag and write `admin.grant` / `admin.revoke` with actor `system`; no API route can change `is_admin` | unit, API | FR-19 |
| Audit endpoint | Filters by target, actor, action and date range; pagination; admin only | API | FR-20 |
| Performance | Benchmark script: `GET /apps` p95 < 300 ms with 10 000 apps (run locally and before M0 close, not on every PR) | benchmark | NFR-11 |
| Markdown renderer | Allowlisted elements render; raw HTML, `<script>`, event attributes, `javascript:` and `data:` links are dropped; images become links; headings clamp to 2–4 | unit (Vitest) | SEC-7 |
| API client | Attaches the CSRF header on writes; maps 422 errors to fields | unit (Vitest) | SEC-3, UX-4 |
| Session store | Loads `/me` once; resets on sign-out | unit (Vitest) | §14.2 |
| Components | Badges always carry text; skeleton appears only after 300 ms; error state offers Try again; confirm dialog names the object and, when irreversible, needs the typed name; form error summary takes focus and links to fields; external links have `rel="noopener noreferrer"` and screen-reader text; dates show absolute + relative | unit (Vitest) | UX-3, UX-4, UX-5, UX-8, UX-11, UX-13 |
| Home | Step statuses follow the milestone configuration; app count from `total`; empty-catalog message | unit (Vitest) | FR-21 |

### 4.2 Unit and API tests — M1

In change 002, §4.2. The number is kept so section references stay the same in both plans.

### 4.3 End-to-end tests (Playwright, composed stack)

Every spec runs axe on each page it visits, in light and dark themes, and fails on serious or critical violations (UX-1). Sign-in uses the test-only fake GitHub (R4). E11 – E19 (M1) are in change 002.

| # | Spec | Covers | Phase |
|---|---|---|---|
| E1 | **Layout, CSP and accessibility smoke:** every M0 route renders with the sidebar and records **zero CSP violations** (`securitypolicyviolation` listener), including after opening dialogs, toasts and selects; skip link works; keyboard-only navigation reaches every control; no horizontal scroll at 360 px; top bar menu below 768 px; reduced motion removes transitions | FR-1, SEC-6, D-1, UX-1, UX-6, UX-7, UX-9 | 2 |
| E2 | **Home:** search box opens `/apps?q=…`; app count; three steps with text statuses; category tiles link to `/categories/:id`; recent apps; "See all apps"; empty-catalog message | FR-21, §6.4 | 2 |
| E3 | **Browse:** search, filter by category and tag, sort, paginate; reload and back/forward restore the view; empty-filter message with Clear filters; detail page shows licence, links (new tab), Community listing notice; unknown slug shows Not found | FR-2 – FR-5, FR-18, FR-22, UX-2, UX-11 | 2 |
| E4 | **Load error:** API failure shows "Could not load apps." and Try again recovers | UX-3 | 2 |
| E5 | **Sign-in and sign-out:** Provider section appears after sign-in; `next=` returns to the register form from the Home panel; sign-out clears the session | FR-6, FR-7, FR-21, §7.4 (3) | 3 |
| E6 | **Provider lifecycle:** register a draft (with a server 422 shown next to its field and the typed values kept), see it under My apps with the draft notice, publish, find it in the marketplace with the Community badge, unpublish, re-publish | FR-8 – FR-11, UX-4, §7.4 (4) | 3 |
| E7 | **Second user:** cannot see edit actions on another provider's app; direct URL to the edit page shows no data; can report the app and sees the thanks message | FR-11, FR-16, §7.4 (5) | 3–4 |
| E8 | **Moderation:** operator grants admin via CLI; admin sees the report, takes the app down with a reason (confirm dialog names the app); app disappears from the marketplace; provider sees the takedown notice and reason; admin restores it | FR-12, FR-17, FR-19, UX-5, §7.4 (6) | 4 |
| E9 | **Audit:** admin audit page shows every action from E5–E8 with filters; a DB check confirms no IPs in `audit_events` | FR-13, FR-20, §7.4 (7) | 4 |
| E10 | **M0 acceptance run:** E1–E9 in sequence on a fresh database seeded only by migrations | §7.4 (1)–(9) | 4 |

### 4.4 Proof that is not a test

- **Security review** at phase 4 (`security-review` skill plus manual review against the threats listed for step 10), with zero open high or critical findings (S5).
- **Acceptance run** E10 recorded in the closing PR of M0, with the CI run link.
