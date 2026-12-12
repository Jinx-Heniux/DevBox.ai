# Tech Stack: DevBox.ai

> Companion to [`INTENT.md`](./INTENT.md). This file records **what we use and why**. Update it whenever a dependency, tool, or version decision enters or leaves the project.
>
> **Nothing is installed yet.** Everything below marked _Decided_ is a commitment; _Proposed_ is a default we will adopt unless a reason appears; _Open_ is an unresolved question tracked in `INTENT.md`.
>
> DevBox.ai is the **host platform**: everything in this file describes the portal unless it says otherwise. Registered applications may use any stack; §4 says what the portal requires of them, which is very little.

---

## 1. At a glance

| Layer | Choice | Status |
|---|---|---|
| Frontend framework | Vue 3 (Composition API, `<script setup>`) | **Decided** |
| Frontend build tool | Vite | **Decided** |
| Frontend language | JavaScript (ES modules) | **Decided** |
| Routing | Vue Router 4 (`createWebHistory`) | **Decided** |
| State management | none until Phase 2 → Pinia | **Decided** (trigger) |
| Styling | plain CSS + CSS custom properties | **Decided** |
| Fonts | Instrument Sans, Instrument Serif, JetBrains Mono via Google Fonts `<link>` | **Decided** |
| HTTP client | `fetch` (native) | Proposed |
| Backend framework | FastAPI | **Decided** |
| Backend language | Python 3.12 | **Decided** |
| ASGI server | Uvicorn (`uvicorn[standard]`) | **Decided** |
| Validation / schemas | Pydantic v2 (via FastAPI) | **Decided** |
| Python env + packages | `uv` (+ `pyproject.toml`, `.python-version`) | **Decided** |
| Lint + format | Ruff (backend); ESLint + Prettier (frontend) | **Decided for Phase 0** |
| Database | seeded in-code catalog in Phase 0 → SQLite in Phase 1 | **Decided** |
| ORM | SQLModel or SQLAlchemy 2.x | Open — chosen at Phase 1 |
| Auth | Phase 2; approach open | Deferred |
| Testing (frontend) | Vitest | Proposed, from Phase 1 |
| Testing (backend) | pytest + `httpx` / `TestClient` | Proposed, from Phase 1 |
| Version control | Git + GitHub | **Decided** |
| CI | GitHub Actions | Deferred |
| Containers | Docker | Deferred |
| Deployment | host undecided | Deferred to a future milestone |
| AI agent | Claude Code | **Decided** |
| **Registered apps** | any stack; the app record is the only contract | **Decided** |
| **Sample app (Hello / Echo)** | FastAPI + plain HTML, separate process, port 8001 | **Decided** |

---

## 2. Frontend

### Vue 3 — **Decided**

The framework for the portal SPA.

- Use the **Composition API** with `<script setup>` — this is current idiomatic Vue, and skills transfer to React hooks more readily than the old Options API.
- **Why Vue over React/Svelte/Angular:** single-file components keep template, logic, and style in one readable unit; the learning curve is gentle; the official router and state libraries mean fewer ecosystem decisions to make while learning. Learning Vue is also one of the two reasons the portal exists (`INTENT.md`).

### Vite — **Decided** (2026-12-11)

Dev server and build tool. Effectively the default for new Vue projects (`npm create vue@latest`). Gives instant hot-module reload and a dev proxy, which we use to forward `/api/*` to FastAPI so the browser sees one origin and CORS stays out of Phase 0.

The portal uses Vite for its dev server, `/api` proxy and build, and nothing more. The box discovery of the earlier design (`import.meta.glob`) is gone, so Vite could be replaced without rewriting app code.

### JavaScript — **Decided** (2026-12-10)

Plain JavaScript with ES modules, not TypeScript. Scaffold with `npm create vue@latest` and decline TypeScript. Applies to the portal only; registered apps choose their own language.

- **Why:** fewer moving parts and a faster route to a working screen. Vue's own documentation and tutorials assume JS, so there is no translation step while learning the framework itself.
- **What we give up:** typed API responses would have caught frontend/backend drift at build time. Instead the contract is enforced by the backend's Pydantic response models and the OpenAPI schema at `/docs` — read by a human, not by a compiler.
- **The migration could be a lesson.** Converting the portal to TypeScript later teaches more than starting there would, because the before-and-after is visible.

Resolved as open question #1 in `INTENT.md`.

### Vue Router 4 — **Decided** (2026-12-11)

Every page has a route, so the URL always reflects what is on screen. Makes links shareable and reloads behave correctly.

- Routes: `/` (Home), `/apps` (Browse), `/apps/:slug` (App detail), and the catch-all `/:pathMatch(.*)*` for the not-found page.
- Search and filters are **query parameters** (`/apps?q=&category=&tech=`), so a filtered view is a shareable URL.
- **Launch is not a route.** It is an external link to the app's own URL (§4).
- **HTML5 history mode** (`createWebHistory`), so URLs are `/apps/hello-echo` rather than `/#/apps/hello-echo`. History mode needs the server to answer every unknown path with `index.html`. Vite's dev server does this already. **Any future static host must be configured with an SPA fallback** — a known item for deployment (question 12 in `INTENT.md`).

### State management — **none until Phase 2**

Component-local state plus props/events is sufficient for a read-only catalog and for forms. **Pinia** is the Vue-native choice once state must survive navigation between pages — concretely, the signed-in session introduced in Phase 2. Adding it before then is boilerplate without benefit. Resolved as question #3 in `INTENT.md`.

### Styling — plain CSS, **Decided** (2026-12-10)

Scoped CSS in single-file components, with CSS custom properties for a small design-token set (colours, spacing, font sizes) so a later theme switch is a variable change.

The tokens live in **one global stylesheet, `src/styles/tokens.css`**, imported once in `main.js`. It defines the light values on `:root` and redefines them inside `@media (prefers-color-scheme: dark)`, so dark mode is handled entirely there. Everything else is scoped CSS that refers to tokens and never to raw colour values. Token values are listed in `SPEC.md` §5.3.

- **Why not Tailwind/a component library:** writing the sidebar layout by hand with flexbox/grid teaches layout; a library would hide exactly the thing worth learning. A UI library becomes reasonable once a feature needs complex widgets (data tables, date pickers) — and adopting it is then that feature's lesson, not a shortcut taken up front.

Resolved as open question #2 in `INTENT.md`.

### Fonts — Google Fonts `<link>`, **Decided** (2026-12-11)

Instrument Sans (headings and body), Instrument Serif (tagline only) and JetBrains Mono (code, numbers, identifiers), as set by the project `brand` skill. Loaded with one `<link>` in `index.html`: no npm dependency, but a third-party request per page load and system fallback fonts when offline. Self-hosting through `@fontsource/*` packages was considered and not taken.

### HTTP — _Proposed: native `fetch`_

No `axios` until something concretely needs it (interceptors, upload progress). `fetch` is in the platform and is what the knowledge transfers to.

---

## 3. Backend

### FastAPI — **Decided**

The portal's JSON API.

- **Why:** Pydantic models give request/response validation for free; OpenAPI docs are generated automatically at `/docs`, which doubles as a hand-testing UI; async support is built in; the type-hint-driven style teaches modern Python. Learning FastAPI is the other reason the portal exists.

### Python 3.12 — **Decided**

3.12.3 is installed on the dev machine. Target 3.12+; use modern syntax (`list[str]`, `X | None`, `match`) rather than legacy `typing` equivalents.

### Uvicorn — **Decided** (2026-12-11)

The ASGI server. `uvicorn app.main:app --reload` for development. A production server choice (Gunicorn + Uvicorn workers, or similar) is deferred along with deployment.

Installed as **`uvicorn[standard]`**. The extra adds `uvloop` (faster event loop), `httptools` (faster HTTP parsing) and `watchfiles` (efficient file watching for `--reload`). None of them changes how code is written; plain `uvicorn` would also work.

### Pydantic v2 — **Decided** (2026-12-11)

Arrives with FastAPI. Version 2 specifically (`field_validator`, `StringConstraints`); v1 is not an option. Used for request bodies and response models. Response models are not optional decoration — they are what makes the OpenAPI schema (and therefore the frontend's contract) accurate.

### Environment and package management — `uv`, **Decided** (2026-12-10)

`uv` manages the Python version, the virtual environment, and the dependencies, with `pyproject.toml` + `uv.lock` committed. Not `venv` + `pip` + `requirements.txt`.

- **Why:** one tool instead of three, fast enough that environment management stops being something to think about, and lockfiles by default — so the environment is reproducible rather than approximately reproducible.
- **The fundamentals are not skipped.** `uv` creates an ordinary `.venv`; virtual environments, lockfiles and dependency resolution are all still on display, just not hand-assembled.
- **Two projects.** `backend/` (the portal) and `apps/hello-echo/` (the sample app) are separate `uv` projects with separate lockfiles.
- **Prerequisite:** `uv` is **not yet installed** on the dev machine. Installing it is the first step of backend scaffolding (`curl -LsSf https://astral.sh/uv/install.sh | sh`, or via the distro/pipx).
- **Pinning Python:** `uv init` writes `requires-python = ">=3.12"` into `pyproject.toml` and a `.python-version` file; both are committed, so every machine resolves the same interpreter.
- **Commands:** `uv sync` to materialise the environment, `uv add <pkg>` to add a dependency, `uv run uvicorn app.main:app --reload` to start the server without activating anything by hand.

Resolved as open question #4 in `INTENT.md`.

### Persistence

**Phase 0:** the catalog is two seed lists, `CATEGORIES` and `APPS`, in `backend/app/catalog.py`.

**Phase 1:** **SQLite**, decided. Registration is the portal's core feature, so persistence is a milestone, not something that waits for a box to need it. The ORM (SQLModel or SQLAlchemy 2.x) is chosen when Phase 1 is specified. The seed lists become initial database rows. Postgres only if something ever justifies it.

---

## 4. Registered applications — any stack — **Decided** (2026-12-12)

- **What the portal stores:** the app record (`INTENT.md` → "What an application is"). **What it requires:** a reachable `launch_url`. No SDK, no required endpoints, no required language.
- **Launch:** `<a href="{launch_url}" target="_blank" rel="noopener noreferrer">`. The browser goes straight to the app, so there is no CORS between the portal and an app, and no portal code runs inside one.
- **Local ports:** portal frontend `5173`, portal backend `8000`, local apps `8001` and up, one port per app, recorded in its `launch_url`.
- **Hello / Echo:** `apps/hello-echo/`, its own `uv` project (`pyproject.toml`, `uv.lock`, `.python-version`). One FastAPI file serves an HTML page and `POST /api/echo`. Started with `uv run uvicorn main:app --port 8001`. It shares no code with `backend/`.
- **Not supported yet:** iframe embedding (deferred), reverse proxy (declined), reachability checks (question 23 in `INTENT.md`), manifest files (question 22).

---

## 5. Repository layout

Planned shape for Phase 0.

```
DevBox.ai/
├── AGENTS.md
├── README.md                # how to run it (written in Phase 0)
├── docs/                    # INTENT, TECH_STACK, SPEC, STATUS, PROMPT_LOG
├── frontend/                # the portal UI — Vue + Vite SPA
│   ├── src/
│   │   ├── main.js          # createApp, router, imports styles/tokens.css
│   │   ├── App.vue          # sidebar + main-area layout
│   │   ├── api.js           # thin fetch wrappers
│   │   ├── styles/          # tokens.css — the one global stylesheet
│   │   ├── router/
│   │   ├── components/      # Sidebar, AppCard, CategoryBadge, TechTag, SearchBox
│   │   └── pages/           # Home, Browse, AppDetail, NotFound
│   ├── index.html
│   ├── package.json
│   └── package-lock.json    # committed, so the install is reproducible
├── backend/                 # the portal API — FastAPI
│   ├── app/
│   │   ├── main.py
│   │   ├── catalog.py       # CATEGORIES + APPS seed data
│   │   ├── routers/         # health, categories, apps
│   │   └── schemas/         # Category, AppSummary, AppDetail
│   ├── tests/               # from Phase 1
│   ├── pyproject.toml
│   ├── .python-version      # committed; pins the interpreter for uv
│   └── uv.lock              # committed, so the env is reproducible
└── apps/                    # sample apps — NOT part of the portal
    └── hello-echo/          # own uv project; port 8001
```

**The rule that matters:** `frontend/` and `backend/` never import from `apps/`, and nothing in `apps/` imports from them. Removed from the old layout: `frontend/src/boxes/` with `registry.js`, `backend/app/boxes/`, and mounting code by slug convention.

---

## 6. How the pieces talk

**Development**

```
browser → localhost:5173 (Vite dev server)
             │
             ├── app assets, HMR
             └── /api/* ──proxy──→ localhost:8000 (Uvicorn → FastAPI, the portal API)

browser → localhost:8001 (Hello / Echo) — opened directly by Launch, not through the proxy
```

Vite's dev proxy forwards `/api/*` to the backend. One origin from the browser's point of view, so **no CORS configuration is needed in Phase 0**. If the frontend is ever served from a different origin than the API, that changes — see open question #12 in `INTENT.md`.

**The Phase 0 contract**

| Endpoint | Request → 200 response |
|---|---|
| `GET /api/health` | → `{ "status": "ok" }` |
| `GET /api/categories` | → `[{ id, title, blurb, order }]` |
| `GET /api/apps` | optional `q`, `category`, `tech` → `[{ slug, name, summary, category, tech, provider, status }]` |
| `GET /api/apps/{slug}` | → full record, including `description`, `launch_url`, `repo_url`; unknown slug → **404** `{ "detail": "App not found" }` |

Search matches `q` case-insensitively as a substring of `name`, `summary` and `tech`, and filters combine with AND.

**Errors.** Validation failures return HTTP 422 with **FastAPI's default body**, `{ "detail": [{ "loc", "msg", "type", … }] }`. The frontend relies on that shape (it shows `detail[0].msg`), so it is part of the contract: replacing FastAPI's error handler is a contract change.

**Later.** Phase 1 adds `POST /api/apps`, `PATCH /api/apps/{slug}` and `DELETE /api/apps/{slug}`, with shapes specified in `SPEC.md` at that point. Hello / Echo's own `POST /api/echo` on port 8001 is **not** part of the portal contract.

---

## 7. Testing — deferred, with a trigger — **Decided** (2026-12-10)

No tests in Phase 0 — the read-only shell is small enough to verify by looking at it. **From Phase 1 (registration) onward, tests are part of "done"**, on the grounds that stored data can be silently corrupted in a way a rendered page cannot. Resolved as open question #9 in `INTENT.md`.

- **Backend:** `pytest` with FastAPI's `TestClient`. Test endpoints through HTTP, not internal functions.
- **Frontend:** `Vitest` with `@vue/test-utils`. Test behaviour users can observe, not implementation details.
- **End-to-end:** Playwright, if and when there is a flow worth protecting.

---

## 8. Tooling and environment

| Tool | Version / choice | Note |
|---|---|---|
| OS | Linux (WSL2 on Windows) | Keep tooling and paths Linux-native |
| Node.js | v26.13.1 installed | Vue/Vite toolchain |
| npm | 11.20.0 installed | Package manager; no reason to add pnpm/yarn yet |
| Python | 3.12.3 installed | Backend runtime |
| uv | **not installed** | Python env + packages; install before backend scaffolding |
| Git | 2.43.0 installed | Remote on GitHub |
| Editor | user's choice | — |
| AI agent | Claude Code | Primary implementer; see `AGENTS.md` |

**Code quality tooling — Decided for Phase 0 (2026-12-11), set up at scaffold time.** Consistent formatting matters more when an agent is generating most of the code.

- Frontend: **ESLint + Prettier**, accepted when `npm create vue@latest` offers them. Without TypeScript, the linter is the only automated guard on the frontend.
- Backend: **Ruff** for linting and formatting (one fast tool replacing Black + isort + Flake8), added as a dev dependency with `uv add --dev ruff`.

**Versions.** The lockfiles — `frontend/package-lock.json` and `backend/uv.lock`, both committed — are the source of truth for exact versions. This file records only the **major version** of each package, filled in when it is first installed; no versions are pinned in the docs before then. Changing a major version is a decision and gets a row in the decision log.

| Package | Major version |
|---|---|
| Vue | 3 |
| Vue Router | 4 |
| Vite | _on install_ |
| ESLint / Prettier | _on install_ |
| FastAPI | _on install_ |
| Uvicorn | _on install_ |
| Pydantic | 2 |
| Ruff | _on install_ |

---

## 9. Explicitly out of scope for now

Named so that "we haven't got there yet" is never confused with "we forgot".

Docker / Compose · CI pipelines · Postgres or any hosted database · Redis or caching · background job queues (Celery, ARQ) · server-side rendering (Nuxt) · monorepo tooling · observability and metrics · hosting and domains · Kubernetes · iframe embedding of apps · reverse-proxying apps · app reachability monitoring · ratings, reviews, payments, billing · app manifest files.

Authentication is not on this list: it is Phase 2.

Each could become a later phase, or the lesson of an app.

---

## 10. Decision log

Append a row when a status changes from _Open_/_Proposed_ to _Decided_, or when something is replaced.

Rows before 2026-12-12 belong to the box design. They are not edited; rows below say which ones are superseded.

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
