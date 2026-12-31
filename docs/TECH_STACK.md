# Tech Stack: DevBox.ai

> Companion to [`SPEC.md`](./SPEC.md) and [`SECURITY.md`](./SECURITY.md). This file records **what we use and why**. Update it whenever a dependency, tool, or version decision enters or leaves the project.
>
> Backend installed in M0 steps 3–4 and frontend in step 5 (versions in §10). _Decided_ is a commitment; _Proposed_ is a default we will adopt unless a reason appears; _Open_ is an unresolved question tracked in `docs/specs/open-items.md` §16.2; answered questions are in `DECISIONS.md`. The milestone column says when a component is first needed — nothing is introduced earlier.
>
> Re-founded 2026-12-12 for the real product (`PROMPT_LOG.md` #015). Choices whose only justification was learning have been revisited.

---

## 1. At a glance

| Layer | Choice | Status | Needed from |
|---|---|---|---|
| Frontend framework | Vue 3 (Composition API, `<script setup>`) | **Decided** | M0 |
| Frontend language | **TypeScript 5.9** (strict) | **Decided** | M0 |
| Build tool | Vite | **Decided** | M0 |
| Routing | Vue Router 4 (`createWebHistory`) | **Decided** | M0 |
| State | Pinia | **Decided** | M0 |
| UI components | **PrimeVue 4.5.5** (unstyled mode, exact pin), themed from brand tokens | **Decided** (Q30, D-1 revised after the CSP spike) | M0 |
| Styling | CSS custom properties (`tokens.css`) + library theming | **Decided** | M0 |
| Fonts | Instrument Sans, Instrument Serif, JetBrains Mono, **self-hosted** woff2 | **Decided** | M0 |
| Markdown rendering | `markdown-it` 14 (raw HTML off), rendered to VNodes through an allowlist | **Decided** | M0 |
| Accessibility testing | `@axe-core/playwright` 4.14 | **Decided** | M0 |
| CSS lint | stylelint 18 (no raw hex outside `tokens.css`) | **Decided** | M0 |
| Accessibility lint | `eslint-plugin-vuejs-accessibility` 2.6 | **Decided** | M0 |
| API client | generated from OpenAPI (`openapi-typescript` 7 + `openapi-fetch` 0.17) | **Decided** | M0 |
| Backend framework | FastAPI 0.168 | **Decided** | M0 |
| Backend language | Python 3.12 | **Decided** | M0 |
| ASGI server | Uvicorn (`uvicorn[standard]`) | **Decided** | M0 |
| Validation | Pydantic v2 (+ `pydantic-settings` for config) | **Decided** | M0 |
| Python env + packages | `uv` | **Decided** | M0 |
| Database | **PostgreSQL 17** (local: `postgres:17-alpine`, 17.12, pinned by digest) | **Decided** | M0 |
| ORM + migrations | SQLAlchemy 2.1 (async) + Alembic 1.20; **asyncpg 0.32** driver | **Decided** | M0 |
| Authentication | OAuth 2.0 sign-in, **GitHub first**; GitHub calls made with **httpx 0.29** (no OAuth library, D-18); server-side sessions in Postgres | **Decided** | M0 |
| Containers (dev) | Docker + Docker Compose | **Decided** | M0 |
| CI | GitHub Actions; actions and images pinned by commit SHA / digest; read-only token | **Decided** | M0 |
| Lint + format | Ruff, mypy (backend, `scripts/`, `.claude/hooks/`); ESLint, Prettier, `vue-tsc` (frontend) | **Decided** | M0 |
| Testing | pytest 9 + httpx + anyio plugin + pytest-cov; Vitest + Vue Test Utils; Playwright (e2e) | **Decided** | M0 |
| Secret scanning | gitleaks v8.30.1 (CI on every PR and push to `main`, full history and checked-out tree via `make secrets`; official image by digest) | **Decided** | M0 |
| App packaging | OCI image (by digest) + `devbox.yaml` manifest | **Decided** | M1 |
| Self-host bundle | generated Docker Compose file | **Decided** | M1 |
| Image scanning | Trivy | Proposed | M1 |
| Background jobs (M1) | Postgres `jobs` table (`SKIP LOCKED`) + worker process in `backend/app/worker/` | **Decided** | M1 |
| Manifest validation | `jsonschema` against `schemas/devbox.schema.json` | Proposed | M1 |
| Job queue / workflows (M2+) | ARQ or Celery (Redis), or Temporal | _Open_ (Q31) | M2 |
| Demo runtime | Kubernetes + gVisor sandbox, ingress + cert-manager | Proposed | M2 |
| Cloud adapters | OpenTofu or Pulumi, one adapter per cloud | _Open_ (Q32) | M3 |
| Secrets manager | e.g. Vault or the hosting cloud's KMS | _Open_ | M3 |
| Observability | OpenTelemetry, Prometheus, Grafana; structured JSON logs | Proposed | M2 |
| Hosting of DevBox itself | undecided | _Open_ (Q29) | before launch |
| AI agent (builds the repo) | Claude Code | **Decided** | — |

---

## 2. Frontend

### Vue 3 + Vite — **Decided**

The portal SPA. Composition API with `<script setup lang="ts">`. Vite provides the dev server, the `/api` proxy and the production build.

### TypeScript — **Decided** (2026-12-12)

Strict mode. Supersedes the 2026-12-10 JavaScript decision, which was made to keep learning friction low. A product UI with forms, tables and an evolving API contract benefits from type checking; `vue-tsc` runs in CI.

**Typed API contract.** FastAPI's OpenAPI schema is the source of truth. Frontend types are generated from it (`openapi-typescript`), and calls go through a thin typed client (`openapi-fetch`). `npm run api:check` in CI fails when `src/api/schema.d.ts` no longer matches the backend. A backend contract change that breaks the frontend fails the build.

### Component library — **Decided: PrimeVue, unstyled mode** (question 30, 2026-12-13)

Supersedes the 2026-12-10 "hand-written CSS, no library" decision. The product needs data tables, forms with validation, dialogs, steppers and toasts; building these accessibly by hand is not where effort should go.

Requirements for the choice: Vue 3 + TypeScript support, theming that can consume `tokens.css`, accessible components (keyboard, ARIA), a data table with sorting and pagination, active maintenance, and working under a strict CSP with `style-src 'self'` (`SPEC.md` §3). Candidates were PrimeVue, Vuetify, Naive UI and Element Plus. **PrimeVue** was chosen: its unstyled mode lets `tokens.css` drive all styling, it has the full component set (DataTable, Stepper, Toast, Dialog) and documented accessibility. Vuetify's Material look fights the brand; Element Plus is weaker on accessibility; Naive UI injects styles at runtime.

**CSP spike result (2026-12-15, #028).** A throwaway page with DataTable, Dialog, Toast, ConfirmDialog, Stepper, Select, Tabs, Message and the form inputs was served under the `SPEC.md` §3 policy:

- **PrimeVue 5.0.6** fails: it injects `<style>` elements and an inline-styled licence element, and its licence is no longer MIT — it is the proprietary PrimeUI licence, needing a licence key (free Community tier renewed yearly).
- **PrimeVue 4.5.5** (MIT, last 4.x release, April 2026) fails under plain `style-src 'self'` (injected `base` and `virtualscroller` styles plus an empty `<style>`), and **passes with zero violations** when exactly those three hashes are allowed.

Decision: **PrimeVue pinned to exactly 4.5.5** with the hash allowlist. The `package.json` entry is an exact version (no `^`); moving to 5.x is a new decision. Reka UI (headless, MIT) is the fallback if 4.x stops getting security fixes.

### Styling and brand — **Decided**

Brand tokens from the `brand` skill stay: colours, fonts, contrast fixes and dark mode via `prefers-color-scheme`, all defined as CSS custom properties in `src/styles/tokens.css` (values in `SPEC.md` §6). The component library is themed from those tokens; components never use raw colour values. Fonts are the brand's Google Fonts families, **self-hosted** as woff2 files from `frontend/public/fonts/` (SIL Open Font License), so visitors' browsers make no request to Google.

### Vue Router 4 + Pinia — **Decided**

History-mode routing; every page has a URL. Route guards protect provider and admin areas (the server still authorises every request). Pinia holds the session (current user and roles) from M0.

---

## 3. Backend

### FastAPI, Pydantic v2, Uvicorn, Python 3.12, `uv` — **Decided**

FastAPI is the control-plane API. Pydantic models validate every request and declare every response, so the OpenAPI schema is an accurate contract. Configuration comes from environment variables through `pydantic-settings`; `.env` is git-ignored, `.env.example` committed. `uv` manages Python, the environment and dependencies, with `pyproject.toml`, `.python-version` and `uv.lock` committed.

### PostgreSQL + SQLAlchemy 2.x + Alembic — **Decided** (2026-12-12)

Postgres from M0, not SQLite: multi-user data, concurrent workers (M2), transactional instance state, JSON columns for manifests, and full-text search for the catalog. SQLAlchemy 2.x in async mode; every schema change is an Alembic migration, reviewed like code. Locally, Postgres runs in Docker Compose.

### Authentication — **Decided: GitHub OAuth with httpx** (D-18, 2026-12-28)

Sign-in with GitHub first (the natural identity for open-source providers); further OIDC providers later. **No passwords stored.** After the OAuth callback, the backend creates a server-side session referenced by an `HttpOnly`, `Secure`, `SameSite=Lax` cookie. A hosted identity service (Keycloak, Auth0) was considered and not taken for M0 — one OAuth provider does not justify running or paying for one. Authlib was the Proposed client and was declined in M0 step 7 (D-18): state and PKCE are kept server-side in `oauth_states`, so the code exchange, profile call and token revocation are three `httpx` requests in `backend/app/github.py`. See `SECURITY.md` T1.

### Background work — M1 decided; M2 engine _Open_ (question 31)

Provisioning, expiry and reconciliation run in workers, never inside HTTP requests. Candidates: ARQ or Celery on Redis (simple), or Temporal (durable, resumable workflows). Decided when M2 is specified. **M1** needs a worker for release image scanning (pulls and scans take minutes): a worker process in `backend/app/worker/` claims jobs from a Postgres `jobs` table with `SELECT … FOR UPDATE SKIP LOCKED`, using its own database role (`SPEC.md` NFR-30). No new infrastructure. M0 needs no worker.

---

## 4. Packaging and deployment of apps

### Release = OCI image + `devbox.yaml` — **Decided** (M1)

A release pins a container image **by digest** and attaches a `devbox.yaml` manifest from the app's repository, declaring: ports and the HTTP entrypoint, environment variables and secrets, persistent volumes, resource requests, health check, licence (SPDX) and source URL. The manifest has a versioned JSON Schema; the backend validates it on release.

### Deployment targets

| Target | How | Milestone |
|---|---|---|
| **Self-host bundle** | Portal generates a Docker Compose file (and `.env` template) from the manifest; the user runs it | M1 |
| **Public demo** | DevBox-hosted Kubernetes; one namespace per instance, gVisor runtime class, default-deny network policy, quotas, TTL, per-instance subdomain with TLS | M2 |
| **User's cloud** | Per-cloud adapter, IaC-driven, using federated short-lived credentials; the user chooses the cloud | M3 |

Hosting **private** instances on DevBox-owned infrastructure is a non-goal (`SPEC.md` §1.9; question 25 in `DECISIONS.md`).

---

## 5. Repository layout

Planned shape for M0, with later additions marked.

```
DevBox.ai/
├── AGENTS.md
├── README.md
├── Makefile                 # make check (every gate), make test (every test), make format
├── docs/                    # SPEC, STATUS, DECISIONS, TECH_STACK, SECURITY, REVIEW, PROMPT_LOG
│   ├── specs/               # one spec file per area, indexed in SPEC.md §0.1
│   └── changes/             # one folder per change: NNN-name/INTENT.md, PLAN.md
├── .github/workflows/       # CI: lint, typecheck, test, build, audit, secret scan
├── compose.yaml             # local dev: postgres (redis from M2)
├── frontend/
│   ├── src/
│   │   ├── main.ts
│   │   ├── App.vue          # sidebar + main area
│   │   ├── api/             # generated OpenAPI types + typed client
│   │   ├── stores/          # Pinia: session
│   │   ├── router/
│   │   ├── styles/tokens.css
│   │   ├── components/      # incl. markdown/ (allowlisted Markdown → VNode renderer)
│   │   └── pages/           # marketplace, app detail, provider, admin, ...
│   ├── tests/               # Vitest
│   ├── e2e/                 # Playwright
│   └── package.json, package-lock.json, tsconfig.json
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py        # pydantic-settings
│   │   ├── db/              # engine, session, models
│   │   ├── auth/            # OAuth, sessions, permissions
│   │   ├── manifest/        # devbox.yaml validation, Compose generation (M1)
│   │   ├── worker/          # job runner and handlers (M1)
│   │   ├── cli.py           # operator commands, e.g. admin grant
│   │   ├── routers/         # health, catalog, apps, me, admin
│   │   ├── schemas/         # request/response models
│   │   ├── services/        # business logic, owner-scoped data access
│   │   └── audit.py
│   ├── migrations/          # Alembic
│   ├── tests/
│   └── pyproject.toml, uv.lock, .python-version
├── schemas/devbox.schema.json   # manifest schema (M1)
├── deploy/                  # IaC / Helm for DevBox itself and the demo cluster (M2)
└── examples/
    └── hello-echo/          # reference app with Dockerfile + devbox.yaml (M1)
```

---

## 6. How the pieces talk

**Local development**

```
browser → localhost:5173 (Vite) ── /api/* ──proxy──→ localhost:8000 (FastAPI)
                                                          │
                                                          └──→ localhost:5432 (Postgres, Docker Compose)
FastAPI ⇄ github.com (OAuth, using a dev OAuth app registered by the developer)
```

One origin in development, so no CORS configuration. Outside development (and in the e2e tests) the backend serves the built SPA from `frontend/dist` itself (`FRONTEND_DIST`), still one origin. API routes are versioned under **`/api/v1`**. The API contract is in `SPEC.md` §13.

**Errors.** Validation failures return FastAPI's default 422 body. Other errors return `{ "detail": "<message>" }` with the appropriate status (401, 403, 404, 409).

---

## 7. Quality gates

All run in CI on every pull request and must pass before merge:

- **Backend:** `ruff check` (incl. cyclomatic complexity ≤ 10 per function, `C901`), `ruff format --check`, `mypy`, `pytest` (against a Postgres service container), `alembic check` plus an upgrade → downgrade -1 → upgrade round trip, line coverage ≥ 85 % on `services/` and `auth/`.
- **Frontend:** `eslint` with no warnings (incl. `vue/no-v-html` as error, `eslint-plugin-vuejs-accessibility` recommended rules, `complexity` ≤ 10 per function), `prettier --check`, stylelint, `vue-tsc --noEmit`, `vitest` with coverage ≥ 80 % lines, statements, functions and branches on `src/`, a check that the generated API client matches the OpenAPI schema, production build.
- **End-to-end:** Playwright against the composed stack (from the first user-facing flow), with axe on every page in both themes: no serious or critical violations.
- **Security:** dependency audit (`pip-audit`, `npm audit`), secret scanning (gitleaks), and from M1 image scanning (Trivy).
- **Repository:** coding-agent hook tests and the spec check (`make spec-check`, which also checks the prompt blocks in `docs/PROMPT_LOG.md`); the Python in `scripts/` and `.claude/hooks/` gets the backend's ruff rules (`ruff.toml` at the repo root extends `backend/pyproject.toml`), `ruff format --check` and mypy strict (`make lint-tools`, `make typecheck-tools`, run in CI's Backend job).

**Locally:** `make check` runs every gate above except the dependency audits (`make audit`) and image scanning; `make check-quick` leaves out the end-to-end tests. Both also run the coding-agent hook tests (`make test-hooks`) and the spec check (`make spec-check`: every file in `docs/specs/` is in the index in `SPEC.md` §0.1, each requirement ID and section number is defined once, relative links resolve; `scripts/check_spec.py`, standard-library Python, #045; and every prompt in `docs/PROMPT_LOG.md` closes on a fence of its own length, `scripts/check_prompt_log.py`, #050). Git hooks (lefthook, §8) run a quick subset on every commit.

**One definition.** Each gate is a target in the repo-root `Makefile`, and CI's steps call those targets (`make lint-backend`, `make coverage-unit`, `make test-e2e`, …), so a gate is added or changed in one place. CI keeps its parallel jobs and adds only what is its own: service containers, installs, the production build, the compose validation, and a **Repo hygiene** job that runs `make test-hooks` and `make spec-check` and checks that every non-merge commit in a pull request has a `#NNN — ` subject (`scripts/check-commit-msg.sh`, the lefthook `commit-msg` rule, enforced for commits made without lefthook). CI runs on pull requests, on pushes to `main`, and by hand on any branch (`workflow_dispatch`). Thresholds are only raised, never lowered to get a pass.

**Versions.** Lockfiles (`frontend/package-lock.json`, `backend/uv.lock`) hold exact versions. This file records major versions once installed; changing a major version gets a decision-log row.

---

## 8. Tooling and environment

| Tool | Version | Note |
|---|---|---|
| OS | Linux (WSL2 on Windows) | Linux-native paths and tooling |
| Node.js | v26.13.1 installed | Frontend toolchain; CI uses Node 26 (`engines` enforces it) |
| npm | 11.20.0 installed | |
| Python | 3.12.3 installed | |
| uv | 0.13.15 installed | |
| Docker | 29.7.2 installed | Local Postgres; image builds |
| Docker Compose | v5.5.0 installed | |
| Git | 2.43.0 installed | Remote on GitHub |
| GNU Make | 4.3 installed | Repo-root `Makefile`: `make test` runs every test suite (#032); `make check` runs every quality gate (#039) |
| lefthook | 2.3.2 installed | Git hooks from `lefthook.yml` (#041): `pre-commit` formats staged files, then lint, vue-tsc, mypy and gitleaks on the staged changes (ruff and mypy also on `scripts/` and `.claude/hooks/`, #046); `commit-msg` requires `#NNN — ` subjects. Install the pinned binary from its GitHub release (check `lefthook_checksums.txt`) onto `PATH`, then run `lefthook install` once per clone |
| AI agent | Claude Code | See `AGENTS.md`. Project hooks in `.claude/settings.json`, scripts and their tests in `.claude/hooks/` (#041). Subagents in `.claude/agents/`: `reviewer` and `ui-check`, both on Sonnet (#044). Playwright MCP server `@playwright/mcp` 0.0.87, pinned in `.mcp.json` (#044) |

---

## 9. Explicitly out of scope

Payments, billing or metering of any kind · hosting private instances on DevBox infrastructure · proprietary apps · server-side rendering (Nuxt) · microservices split of the API · multi-region DevBox · organisations and teams (later idea) · in-product AI assistant (question 35).

---

## 10. Decision log

Append a row when a status changes from _Open_/_Proposed_ to _Decided_, or when something is replaced.

Rows before 2026-12-12 belong to the earlier learning framings. They are not edited; later rows say which ones are superseded.

| Date | Decision | Rationale |
|---|---|---|
| 2026-12-09 | Vue 3 frontend, FastAPI backend | Set by project intent; fixed so effort goes into the boxes, not the foundation |
| 2026-12-09 | No database, no state library, no auth, no Docker in Phase 0 | Smallest thing that works end to end; each gets added by the box that needs it |
| 2026-12-10 | Frontend language: **JavaScript**, not TypeScript | Reverses the earlier TS lean. TS friction lands on every box; Vue's docs assume JS. Migrating to TS later becomes a box of its own, and a better lesson for having a before-and-after |
| 2026-12-10 | Python env + packages: **`uv`**, not `venv` + `pip` | Reverses the earlier pip lean. One tool for versions, envs and packages; lockfiles by default; the fundamentals are still visible. Must be installed before backend scaffolding |
| 2026-12-10 | Styling: **plain CSS** confirmed; no Tailwind or component library | Hand-writing the layout teaches the thing a framework would hide. Revisit only when a box needs complex widgets |
| 2026-12-10 | Testing: mandatory from the **first box that persists data** | Rendered pages can be checked by eye; stored data can be corrupted silently |
| 2026-12-10 | Deployment deferred to a future box, not ruled out | Hosting is itself worth learning. Don't contort the architecture now, but don't foreclose it either |
| 2026-12-10 | Boxes classified into **six domains** — `cs`, `se`, `ai-data`, `cloud`, `it-sec`, `craft` | The subject is computing as a whole, not web development. `craft` exists so the AI-native SDLC has somewhere to live |
| 2026-12-10 | **Hierarchy in the data, flat sidebar.** Every box carries `domain`, `subdomain` and `status` from the first commit; the sidebar stays a flat list until ~8 boxes | Grouping then becomes a frontend-only change with no data migration, so the taxonomy costs nothing until it pays |
| 2026-12-10 | Box folders stay **flat and slug-keyed**, mirroring no taxonomy; registration lives in `backend/app/catalog.py` | Reclassifying a box is a one-field edit, and "self-contained and removable" stays literally true |
| 2026-12-11 | Box registration revised: **the catalog drives everything** — `main.py` mounts box routers by looping `BOXES` (`has_api`), the frontend finds `boxes/<slug>/index.vue` via `import.meta.glob` | Adding a box had turned out to need three shared edits; now it needs one. Per-box manifests and three explicit edits not taken. Revises question 7 in `INTENT.md` |
| 2026-12-11 | Box list endpoint renamed **`GET /api/projects` → `GET /api/boxes`** | Matches `BOXES`, `/box/:slug` and `boxes/`; free to change before any code exists |
| 2026-12-11 | Fonts: **Instrument Sans, Instrument Serif, JetBrains Mono via Google Fonts `<link>`** | Set by the `brand` skill; a `<link>` adds no npm dependency. `@fontsource/*` self-hosting not taken |
| 2026-12-11 | Dark mode follows `prefers-color-scheme`, no toggle; darker Cerulean/Raspberry fills for small white text | Brand defines both themes; brand pairings fail WCAG AA at small sizes. See `SPEC.md` §5.3 |
| 2026-12-11 | Vite, Vue Router 4 (`createWebHistory`), Uvicorn (`uvicorn[standard]`) and Pydantic v2 moved from _Proposed_ to **Decided** | `SPEC.md` depends on each: `import.meta.glob` is Vite-only, reload-safe URLs need history mode, the echo validation uses v2-only APIs |
| 2026-12-11 | Ruff, ESLint and Prettier **Decided for Phase 0**, set up at scaffold time | `SPEC.md` build order sets them up at scaffold time; this file had said "deferred" and "at scaffold time" in the same section |
| 2026-12-11 | Box modules move to **`backend/app/boxes/`**; `app/routers/` keeps shell endpoints only | A box with slug `catalog` or `health` would otherwise make the startup loop load the shell's module instead of the box's |
| 2026-12-11 | Version policy: **lockfiles hold exact versions; this file records majors on first install**; `package-lock.json` and `.python-version` committed | `SPEC.md` pins nothing; a policy avoids docs and lockfiles drifting apart |
| 2026-12-12 | **Intent re-founded: DevBox.ai is an app marketplace.** Vue + FastAPI are the host platform; registered apps may use any stack | Learning Vue/FastAPI is the portal's purpose; other technologies are learned through separate apps. `PROMPT_LOG.md` #014 |
| 2026-12-12 | Box machinery **removed**: `src/boxes/` + `registry.js`, `app/boxes/`, slug-convention mounting, `GET /api/domains`, `GET /api/boxes`, the portal's `POST /api/echo` | Apps are records, not code inside the portal. Supersedes the 2026-12-10 domain/folder rows and the 2026-12-11 catalog, `/api/boxes` and `app/boxes/` rows |
| 2026-12-12 | Contract: `GET /api/categories`, `GET /api/apps` (`q`, `category`, `tech`), `GET /api/apps/{slug}` | Browse, search and detail are the read side of a marketplace |
| 2026-12-12 | **Launch** = link to `launch_url` in a new tab; iframe deferred, reverse proxy declined | Keeps the portal out of apps' traffic; no CORS between portal and apps |
| 2026-12-12 | Taxonomy: five categories + free-form tech tags; the six domains dropped | Categories answer "what does it do", tags "what is it built with" |
| 2026-12-12 | SQLite moves from "when a box needs it" to **Phase 1** | Registration is the core feature |
| 2026-12-12 | Hello / Echo becomes a separate sample app in `apps/hello-echo/` (FastAPI, port 8001, own `uv` project) | Proves the launch path and the decoupling in Phase 0 |
| 2026-12-12 | Pinia trigger re-anchored to Phase 2's session | Cross-box state no longer exists as a concept |
| 2026-12-12 | **Re-founded as a real product** (#015): open-source app marketplace with public demo and private instance deployment. Supersedes the #014 learning-marketplace rows above | Learning is no longer a goal; choices justified only by learning are revisited |
| 2026-12-12 | Frontend language **TypeScript** (strict), with types generated from OpenAPI | Supersedes the 2026-12-10 JavaScript row. A product UI and an evolving contract need type checking |
| 2026-12-12 | **Component library** adopted in principle, themed with brand tokens; library open (Q30) | Supersedes the 2026-12-10 plain-CSS row. Tables, forms, dialogs and wizards should not be hand-built |
| 2026-12-12 | **PostgreSQL + SQLAlchemy 2.x + Alembic from M0**, not SQLite | Supersedes the #014 SQLite row. Multi-user data, concurrent workers, transactional state |
| 2026-12-12 | Pinia, Docker + Compose, GitHub Actions CI and full test tooling (pytest, Vitest, Playwright) **from M0**; mypy and `vue-tsc` added | Supersedes the 2026-12-09 "no state, no Docker" and 2026-12-10 testing rows. Tests and CI are part of done for a product |
| 2026-12-12 | Sign-in via **GitHub OAuth** (Authlib), server-side sessions — _Proposed_ | Natural identity for open-source providers; no passwords stored. Hosted identity service not taken for M0 |
| 2026-12-12 | Apps packaged as **OCI image by digest + `devbox.yaml`**; first private-instance target is a **self-host Compose bundle**, then the **user's own cloud** (cloud chosen by the user) | Decisions 2 and 3 of #015. Zero cost to DevBox first; per-cloud adapters follow demand |
| 2026-12-12 | **Public demo instances DevBox-hosted** on Kubernetes with gVisor, quotas and TTL — runtime _Proposed_ | Decision 1 of #015. DevBox carries the demo cost (Q29) |
| 2026-12-12 | API versioned under **`/api/v1`**; repo layout adds `compose.yaml`, `.github/workflows/`, `workers/`, `deploy/`, `examples/`; `apps/` removed | Product API needs a stable versioned contract; layout follows the milestones |
| 2026-12-13 | **Component library: PrimeVue, unstyled mode** (Q30) | Themed fully from `tokens.css`, full component set, documented accessibility, can meet `style-src 'self'`; confirmed by a CSP spike before the frontend skeleton. `SPEC.md` D-1, `PROMPT_LOG.md` #021 |
| 2026-12-13 | **Fonts self-hosted** (woff2 under `frontend/public/fonts/`) | Supersedes the 2026-12-11 Google Fonts `<link>` row. No visitor IPs sent to Google (EU data protection), no CSP exceptions. D-2 |
| 2026-12-13 | **Accessible brand variants**: `#0C617D` / `#C8113D` fills under 24 px, `#6B858E` control borders | Brand white-on-Cerulean/Raspberry pairings fail WCAG AA; brand skill updated. D-3 |
| 2026-12-13 | **M1 worker on a Postgres job table** in `backend/app/worker/`; `workers/` at the repo root dropped | Supersedes "M0 and M1 need no worker" and the `workers/` path in the 2026-12-12 layout row. Scans cannot run in a request; no new infrastructure. Q31 still open for M2. D-13 |
| 2026-12-15 | **PrimeVue pinned to 4.5.5; CSP allows its runtime styles by exact hash** | CSP spike (#028): PrimeVue injects `<style>` even unstyled, so plain `style-src 'self'` fails; 5.x moved to a proprietary licence. Revises the 2026-12-13 PrimeVue row. Declined: PrimeVue 5, Reka UI, `'unsafe-inline'`. `SPEC.md` D-1 |
| 2026-12-15 | **Repo skeleton** (M0 step 2, #029): local Postgres 17.12 in `compose.yaml`; gitleaks v8.30.1 Proposed → Decided; CI actions and images pinned by commit SHA / digest | PostgreSQL 17 is the current stable major; digests and SHAs stop a moved tag from changing what runs (SECURITY.md T11). gitleaks runs from its official container image, so no third-party action and no licence key is needed |
| 2026-12-15 | **Backend skeleton** (M0 step 3, #029): FastAPI 0.168, Uvicorn 0.57, Pydantic 2.14, pydantic-settings 2.16, SQLAlchemy 2.1, Alembic 1.20, **asyncpg 0.32** (new: async Postgres driver); dev: pytest 9.2, pytest-cov 7.1, httpx 0.29, anyio 4.16, Ruff 0.17, mypy 2.4 (strict), pip-audit 2.10; uv 0.13.15 in CI via `astral-sh/setup-uv` pinned by SHA | Majors recorded on first install (version policy). asyncpg is the standard async driver for SQLAlchemy on Postgres. Async tests use AnyIO's pytest plugin (already a FastAPI dependency) instead of adding pytest-asyncio |
| 2026-12-16 | **Catalog data and API** (M0 step 4, #029): no new dependencies. Search uses Postgres full-text search (`english` configuration, weighted generated `tsvector`, GIN index, prefix matching); the OSI licence list is bundled from `spdx.org/licenses/licenses.json` (list 3.29.0) and refreshed by `scripts/update_spdx.py`; coverage measures greenlets (`concurrency = ["greenlet", "thread"]`) | Postgres search meets NFR-11 at 10 000 apps (benchmark p95 84 ms) with no search service. SQLAlchemy's asyncio layer runs in greenlets, so without the setting coverage under-reports async code |
| 2026-12-16 | **Frontend skeleton and browse pages** (M0 steps 5–6, #031): Vue 3.5, Vue Router 5.6, Pinia 4.1, PrimeVue 4.5.5 (unstyled, themed by pass-through classes), `openapi-fetch` 0.17, `markdown-it` 14.3; dev: Vite 8.4, `@vitejs/plugin-vue` 6.1, **TypeScript 5.9**, `vue-tsc` 3.3, Vitest 5.1 + `@vitest/coverage-v8`, Vue Test Utils 2.6, jsdom 31, ESLint 10 + `typescript-eslint` 8.74 + `eslint-plugin-vue` 10 + `eslint-config-prettier`, Prettier 3.10, stylelint 18 + `stylelint-config-standard` / `-html` + `postcss-html`, `openapi-typescript` 7.13, Playwright 1.65 + `@axe-core/playwright` 4.14. Proposed → Decided: `markdown-it`, axe, stylelint, `openapi-typescript`, `openapi-fetch`. npm resolves only releases at least 14 days old and runs no install scripts (`frontend/.npmrc`); CI action `actions/setup-node` v7.1.0 and `actions/upload-artifact` v7.0.2 pinned by SHA | Majors recorded on first install. TypeScript 7 (current) was declined: `typescript-eslint` supports < 6.1 and `openapi-typescript` needs 5.x, so 5.9 is the newest every tool accepts. The release-age rule and disabled install scripts cut the window for a hijacked package (T11). `npm audit` reports 5 moderate advisories in `@vue/test-utils`' dev-only HTML formatter (`js-beautify` → `glob`/`minimatch`); the CI gate is high and above (SEC-12) |
| 2026-12-17 | **GNU Make as the test entry point** (#032): repo-root `Makefile`, `make test` runs Vitest, backend pytest, then the build and Playwright | One command for a two-language repo from the root, without the frontend package running Python. `npm test` stays Vitest only, so CI is unchanged; `make test` rejects `.only` (`--allowOnly=false`, `--forbid-only`) so the gate cannot quietly run fewer tests; no package dependency added |
| 2026-12-23 | **`make check`: every quality gate locally** (#039): `make check`, `make check-quick` (alias `check:quick`), `make format`, `make audit`. Cyclomatic complexity ≤ 10 per function (ESLint `complexity`, ruff `C901`); frontend unit coverage ≥ 80 % on all four metrics; `alembic check` also runs as a pytest; gitleaks scans the history and the working tree minus git-ignored files, with the same pinned image as CI (`scripts/secret-scan.sh`). New dev dependency `eslint-plugin-vuejs-accessibility` 2.6.3 (recommended rules; `label-has-for` accepts `for`/id or nesting). CI ESLint now fails on warnings and Vitest runs with coverage | Local and CI gates match, so CI failures are found before pushing. Complexity 10 is McCabe's guideline and ruff's default; the code already met it apart from the Markdown renderer, which was split up. `ty` was declined: mypy strict with the pydantic plugin stays (`ty` is pre-1.0 and has no pydantic plugin). The audits stay out of `make check` because they query live advisory databases and a new advisory would fail unrelated work; a pre-existing high advisory in `postcss-html` → `htmlparser2` → `domutils` (stylelint's HTML parser, dev only, no fixed version upstream) makes `npm audit --audit-level=high` fail on `main` today. The accessibility plugin is the Vue counterpart of `eslint-plugin-jsx-a11y` and catches label, alt-text and ARIA errors before axe runs |
| 2026-12-23 | **npm override for `domutils`** (#040): `frontend/package.json` `overrides` pins `domutils` to 4.1.2 only under `postcss-html` → `htmlparser2` (dev only, stylelint's parser for `<style>` in `.vue`). Fixes the high advisories GHSA-42h4-gpjh-8xhf and GHSA-67qx-9g9r-35qr (and four moderate ones, all `domutils` ≤ 4.0.2) that failed `npm audit --audit-level=high`. Remove the override once `postcss-html` depends on `htmlparser2` ≥ 12 | `postcss-html` 2.0.1 is the latest release and still asks for `htmlparser2` ^9, which pins `domutils` 3.x, so no upstream fix exists. The override is scoped to that one path, so nothing else resolves differently. `domutils` 4 is ESM-only; `htmlparser2` 9 loads it through Node 26's `require()` of ES modules, and `htmlparser2` only re-exports it, so the parser stylelint uses is unchanged. Verified: stylelint still parses `.vue` styles and flags raw hex, `make check-quick` and `make audit` pass. Declined: auditing with `--omit=dev` (would stop auditing every dev dependency and change SEC-12), an allowlisting audit tool (new dependency to hide a fixable finding), dropping `.vue` from stylelint (weakens the token rule). The 5 moderate advisories in `@vue/test-utils`' dev-only `js-beautify` remain, below the gate |
| 2026-12-24 | **Git hooks with lefthook 2.3.2; coding-agent hooks for Claude Code** (#041). lefthook is a pinned standalone binary on each developer's `PATH`, not a package dependency. `pre-commit`: Prettier / ruff format on staged files (re-staged), then ESLint, stylelint, ruff, vue-tsc, mypy and gitleaks on the staged changes (`scripts/secret-scan.sh --staged`); no tests. `commit-msg`: subject starts `#NNN — ` (`scripts/check-commit-msg.sh`). Claude Code (`.claude/settings.json`, Python scripts in `.claude/hooks/`): deny reading or editing `.env` / `.env.*`; deny force-push, push to `main`, merges and skipping git hooks; ask before infrastructure, cloud and data-deleting commands; format each edited file; at the end of a turn block once if the prompt is not logged or, when code changed, if `make check-quick` fails (warn and allow when Docker or Postgres is down) | Turns AGENTS.md guardrails that were instructions into checks. lefthook is a single binary with no runtime, so the repo root gets no Node or Python package; v2.3.2 rather than 2.3.3 keeps the 14-day release-age rule used for npm. Hooks are written in Python (already required) because `jq` is not installed. Declined: lefthook as an npm devDependency in `frontend/` (owner, #041), running tests in `pre-commit` (too slow), the full-history secret scan in `pre-commit` (CI and `make check` do it), blocking the agent when Postgres is down (owner, #041). The agent hooks are a backstop, not a sandbox: a command assembled at run time gets past the Bash patterns |
| 2026-12-24 | **CI calls the Makefile targets** (#042): `typecheck` and `audit` split into frontend and backend targets; new `api-check` target. CI steps call `make` targets instead of repeating the commands; the gitleaks step runs `make secrets`; new **Repo hygiene** job (`make test-hooks`, `#NNN — ` subject on every non-merge commit in a PR); CI's own migration step dropped, because `make coverage-backend` already runs `alembic check` and the upgrade → downgrade -1 → upgrade round trip (`tests/test_db_harness.py`); `workflow_dispatch` trigger added | A gate written in two places drifts; the hook tests ran locally but not in CI (#041 open thread). Declined: one `make check` job in CI (serial behind `.NOTPARALLEL`, stops at the first failure, one red check instead of one per area) and running CI on every push to any branch (each PR commit would run twice, as push and pull-request events do not cancel each other); `workflow_dispatch` covers a branch without a PR. No new dependency |
| 2026-12-25 | **Project subagents and a pinned Playwright MCP server** (#044). `reviewer` (`.claude/agents/reviewer.md`): Sonnet; Read, Grep, Glob and Bash, with Edit and Write disallowed; its own `PreToolUse` hook (`.claude/hooks/readonly_bash.py`, tested in `test_hooks.py`) allows only read-only commands — `git diff/log/show/status/blame` and other read-only git subcommands, `grep`, `rg`, `find` without `-exec`/`-delete`, `ls`, `cat`, `head`, `tail`, `wc`, `sort`, `diff`, `cd`, joined by `|`, `&&` or `||` — and denies redirection, substitution, `;`, background `&`, env prefixes and git global options; it also denies anything bash would expand after the check (`$`, backtick and backslash outside single quotes; braces and globs outside any quotes) and quoted separators such as `'|'`, matches options that write or run a program with their abbreviations and inside short-option clusters, denies `tail -f`, and denies on an exception while checking. Not covered: a read that never ends on an endless file (the Bash tool's timeout ends it), reads outside the repo, `git status`/`git diff` refreshing `.git/index`, and programs that git or rg run from their own configuration, which this repo does not set. `ui-check` (`.claude/agents/ui-check.md`): Sonnet; the `brand` skill preloaded; only Playwright MCP browser tools plus Read, Grep and Glob; `browser_evaluate` allowed for reading computed styles only; click, type, key press and select are available and limited only by its instructions — revisit when the sign-in and Register forms ship (step 7–8); light, dark and phone screenshots in `.playwright-mcp/`. `.mcp.json` pins `@playwright/mcp@0.0.87` (released 2026-12-10) with `--output-dir .playwright-mcp` | A reviewer that cannot write and a browser check that runs the same way every time, both cheaper on Sonnet. The read-only rule is a hook, not only an instruction (`IMPROVE.md`: a tool before a rule). `@latest` broke the exact-pin and 14-day release-age rule; 0.0.88 (2026-12-17) is too new. Declined: screenshots only for `ui-check` (cannot measure fonts or colours, owner #044); the unsafe Playwright tools (`browser_run_code_unsafe`, file upload, drag and drop); letting the reviewer run `make check` (writes coverage files and starts the test database) |
| 2026-12-26 | **Ruff and mypy strict on `scripts/` and `.claude/hooks/`** (#046): `make lint-tools` (ruff format check and ruff check, incl. `C901` ≤ 10) and `make typecheck-tools` (mypy `--strict`), both run with backend's locked tools (`uv run --locked --project backend`), part of `make lint` and `make typecheck`, CI's Backend job and lefthook `pre-commit`. The Claude Code PostToolUse formatter (`.claude/hooks/format_file.py`) also formats agent edits to that Python, from the repo root with the same locked ruff. Repo-root `ruff.toml` extends `backend/pyproject.toml`; unittest-style `test_*.py` files ignore `PT009`, `S101`, `S603` and `S607`. No new dependency | `STANDARDS.md` was unenforced on the hooks that act as security controls and on `check_spec.py` (`IMPROVE.md` ledger, #045). Backend's pinned tools keep one version of ruff and mypy in the repo. Declined: a second Python project at the repo root with its own lock file (two versions of the same tools to keep in step); a uv setup in the Repo hygiene job (the Backend job already has the tools) |
| 2026-12-28 | **GitHub sign-in with httpx, no Authlib** (M0 step 7a, #049, D-18): `httpx` 0.29 moves from a dev dependency to a runtime dependency of the backend (same version); Authlib _Proposed_ → declined; authentication **Decided**. Backend coverage gate now covers `app/auth/` as well as `app/services/` (≥ 85 %, NFR-9) | Server-side state and PKCE leave Authlib only URL building and one form post; one runtime dependency instead of two (Authlib would also bring `cryptography`). `app/auth/` is where the session and CSRF checks live, which NFR-9 names |
| 2026-12-31 | **Lockfile refresh for `js-yaml`; five moderate advisories accepted until 2027-01-08** (#053): `npm audit fix` moved `js-yaml` 4.3.2 → 4.3.3 (high, GHSA-2xrw-5p2q-h55j; CI audit failed), `@redocly/openapi-core` 1.34.24 → 1.34.25 and `minimatch` 11.0.10 → 11.0.13 in `frontend/package-lock.json`; no `package.json` change. Five moderate advisories remain (`minimatch` ≤ 11.0.24 and `glob`, `editorconfig`, `js-beautify`, `@isaacs/nonrecursive-glob-match` through it) | They are in dev tooling only (`npm audit --omit=dev` finds none) and the CI gate is high and above (SEC-12). The patched `minimatch` (11.0.25, published 2026-12-25) is newer than `min-release-age=14` allows (SECURITY.md T11), and the rule is not lowered for moderate findings. **Re-check after 2027-01-08** with `npm audit fix`; `js-beautify` 2.1.0 (published 2026-12-30, installable from 2027-01-13) or a newer `@vue/test-utils` is probably needed for the `editorconfig` and `glob` copies |
