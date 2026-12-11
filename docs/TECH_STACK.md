# Tech Stack: DevBox.ai

> Companion to [`INTENT.md`](./INTENT.md). This file records **what we use and why**. Update it whenever a dependency, tool, or version decision enters or leaves the project.
>
> **Nothing is installed yet.** Everything below marked _Decided_ is a commitment; _Proposed_ is a default we will adopt unless a reason appears; _Open_ is an unresolved question tracked in `INTENT.md`.

---

## 1. At a glance

| Layer | Choice | Status |
|---|---|---|
| Frontend framework | Vue 3 (Composition API, `<script setup>`) | **Decided** |
| Frontend build tool | Vite | **Decided** |
| Frontend language | JavaScript (ES modules) | **Decided** |
| Routing | Vue Router 4 (`createWebHistory`) | **Decided** |
| State management | none (component state only) | **Decided for Phase 0** |
| Styling | plain CSS + CSS custom properties | **Decided** |
| Fonts | Instrument Sans, Instrument Serif, JetBrains Mono via Google Fonts `<link>` | **Decided** |
| HTTP client | `fetch` (native) | Proposed |
| Backend framework | FastAPI | **Decided** |
| Backend language | Python 3.12 | **Decided** |
| ASGI server | Uvicorn (`uvicorn[standard]`) | **Decided** |
| Validation / schemas | Pydantic v2 (via FastAPI) | **Decided** |
| Python env + packages | `uv` (+ `pyproject.toml`, `.python-version`) | **Decided** |
| Lint + format | Ruff (backend); ESLint + Prettier (frontend) | **Decided for Phase 0** |
| Database | none in Phase 0 → SQLite when needed | **Decided for Phase 0** |
| Testing (frontend) | Vitest | Proposed, deferred to first persistence box |
| Testing (backend) | pytest + `httpx` / `TestClient` | Proposed, deferred to first persistence box |
| Version control | Git + GitHub | **Decided** |
| CI | GitHub Actions | Deferred |
| Containers | Docker | Deferred |
| Deployment | host undecided | Deferred to a future box |
| AI agent | Claude Code | **Decided** |

---

## 2. Frontend

### Vue 3 — **Decided**

The framework for the SPA shell and every box's UI.

- Use the **Composition API** with `<script setup>` — this is current idiomatic Vue, and skills transfer to React hooks more readily than the old Options API.
- **Why Vue over React/Svelte/Angular:** single-file components keep template, logic, and style in one readable unit; the learning curve is gentle; the official router and state libraries mean fewer ecosystem decisions to make while learning.

### Vite — **Decided** (2026-12-11)

Dev server and build tool. Effectively the default for new Vue projects (`npm create vue@latest`). Gives instant hot-module reload and a dev proxy, which we use to forward `/api/*` to FastAPI so the browser sees one origin and CORS stays out of Phase 0.

**The app now depends on Vite specifically**, not just on some bundler: box discovery uses Vite's `import.meta.glob("./*/index.vue")` in `src/boxes/registry.js` (see §4). Replacing Vite would mean replacing that mechanism too.

### JavaScript — **Decided** (2026-12-10)

Plain JavaScript with ES modules, not TypeScript. Scaffold with `npm create vue@latest` and decline TypeScript.

- **Why:** fewer moving parts and a faster route to a working screen. Vue's own documentation and tutorials assume JS, so there is no translation step while learning the framework itself. TypeScript's friction would land on every box, and Phase 0's job is to prove the shell works end to end.
- **What we give up:** typed API responses would have caught frontend/backend drift at build time. Instead the contract is enforced by the backend's Pydantic response models and the OpenAPI schema at `/docs` — read by a human, not by a compiler.
- **The migration is the lesson.** Converting the app to TypeScript later is a planned box. Doing it after there is working JS to convert teaches more than starting there would, because the before-and-after is visible.

Resolved as open question #1 in `INTENT.md`.

### Vue Router 4 — **Decided** (2026-12-11)

Each box gets a route (`/box/:slug`), so selecting one from the sidebar changes the URL. Makes links shareable and reloads behave correctly, which hand-rolled conditional rendering does not.

- **HTML5 history mode** (`createWebHistory`), so URLs are `/box/hello-echo` rather than `/#/box/hello-echo`. A catch-all route `/:pathMatch(.*)*` renders the not-found page.
- History mode needs the server to answer every unknown path with `index.html`. Vite's dev server does this already. **Any future static host must be configured with an SPA fallback** — a known item for the deployment box (question 12 in `INTENT.md`).

### State management — **none in Phase 0**

Component-local state plus props/events is sufficient for a sidebar and a content pane. **Pinia** is the Vue-native choice if and when shared cross-box state appears. Adding it before then is boilerplate without benefit.

**The trigger, concretely:** the first time state must be shared *between* boxes, or survive navigation from one box to another — realistically a session or token introduced by the auth playground box. The hard constraint that every box be self-contained and removable makes genuine cross-box state rare by design, so this may stay unneeded for a long time. Resolved as question #3 in `INTENT.md`.

### Styling — plain CSS, **Decided** (2026-12-10)

Scoped CSS in single-file components, with CSS custom properties for a small design-token set (colours, spacing, font sizes) so a later theme switch is a variable change.

The tokens live in **one global stylesheet, `src/styles/tokens.css`**, imported once in `main.js`. It defines the light values on `:root` and redefines them inside `@media (prefers-color-scheme: dark)`, so dark mode is handled entirely there. Everything else is scoped CSS that refers to tokens and never to raw colour values. Token values are listed in `SPEC.md` §5.3.

- **Why not Tailwind/a component library:** writing the sidebar layout by hand with flexbox/grid teaches layout; a library would hide exactly the thing worth learning. A UI library becomes reasonable once a box needs complex widgets (data tables, date pickers) — and adopting it is then that box's lesson, not a shortcut taken up front.

Resolved as open question #2 in `INTENT.md`.

### Fonts — Google Fonts `<link>`, **Decided** (2026-12-11)

Instrument Sans (headings and body), Instrument Serif (tagline only) and JetBrains Mono (code, numbers, identifiers), as set by the project `brand` skill. Loaded with one `<link>` in `index.html`: no npm dependency, but a third-party request per page load and system fallback fonts when offline. Self-hosting through `@fontsource/*` packages was considered and not taken. See `SPEC.md`, concern 6.

### HTTP — _Proposed: native `fetch`_

No `axios` until something concretely needs it (interceptors, upload progress). `fetch` is in the platform and is what the knowledge transfers to.

---

## 3. Backend

### FastAPI — **Decided**

The JSON API.

- **Why:** Pydantic models give request/response validation for free; OpenAPI docs are generated automatically at `/docs`, which doubles as a hand-testing UI; async support is built in for a later WebSockets box; the type-hint-driven style teaches modern Python.

### Python 3.12 — **Decided**

3.12.3 is installed on the dev machine. Target 3.12+; use modern syntax (`list[str]`, `X | None`, `match`) rather than legacy `typing` equivalents.

### Uvicorn — **Decided** (2026-12-11)

The ASGI server. `uvicorn app.main:app --reload` for development. A production server choice (Gunicorn + Uvicorn workers, or similar) is deferred along with deployment.

Installed as **`uvicorn[standard]`**. The extra adds `uvloop` (faster event loop), `httptools` (faster HTTP parsing) and `watchfiles` (efficient file watching for `--reload`). None of them changes how code is written; plain `uvicorn` would also work.

### Pydantic v2 — **Decided** (2026-12-11)

Arrives with FastAPI. Version 2 specifically: `SPEC.md` uses v2-only APIs (`field_validator`, `StringConstraints`), so v1 is not an option. Used for request bodies and response models. Response models are not optional decoration — they are what makes the OpenAPI schema (and therefore the frontend's contract) accurate.

### Environment and package management — `uv`, **Decided** (2026-12-10)

`uv` manages the Python version, the virtual environment, and the dependencies, with `pyproject.toml` + `uv.lock` committed. Not `venv` + `pip` + `requirements.txt`, despite the earlier lean.

- **Why:** one tool instead of three, fast enough that environment management stops being something to think about, and lockfiles by default — so the environment is reproducible rather than approximately reproducible. It is where the ecosystem is heading.
- **The fundamentals are not skipped.** `uv` creates an ordinary `.venv`; virtual environments, lockfiles and dependency resolution are all still on display, just not hand-assembled.
- **Prerequisite:** `uv` is **not yet installed** on the dev machine. Installing it is the first step of backend scaffolding (`curl -LsSf https://astral.sh/uv/install.sh | sh`, or via the distro/pipx).
- **Pinning Python:** `uv init` writes `requires-python = ">=3.12"` into `pyproject.toml` and a `.python-version` file; both are committed, so every machine resolves the same interpreter.
- **Commands:** `uv sync` to materialise the environment, `uv add <pkg>` to add a dependency, `uv run uvicorn app.main:app --reload` to start the server without activating anything by hand.

Resolved as open question #4 in `INTENT.md`.

### Persistence — **none in Phase 0**

The Phase 0 sidebar list is a hard-coded Python list. The first box that needs storage introduces **SQLite** (zero-config, single file, no server), accessed via **SQLModel** or **SQLAlchemy 2.x** — decided at that time. Postgres is the natural next step if a box ever justifies it.

---

## 4. Repository layout

Planned shape for Phase 0. One repo, two clearly separated apps.

```
DevBox.ai/
├── AGENTS.md              # standing instructions for the AI agent
├── README.md              # how to run it (to be written in Phase 0)
├── docs/
│   ├── INTENT.md          # what we're building and why
│   ├── TECH_STACK.md      # this file
│   ├── SPEC.md            # MVP requirements and design
│   └── STATUS.md          # what's actually done
├── frontend/              # Vue + Vite SPA
│   ├── src/
│   │   ├── main.js        # createApp, router, imports styles/tokens.css
│   │   ├── App.vue
│   │   ├── api.js         # thin fetch wrappers
│   │   ├── styles/        # tokens.css — the one global stylesheet
│   │   ├── router/
│   │   ├── components/    # shared UI (Sidebar, Layout, badges)
│   │   ├── pages/         # Home, Box, NotFound
│   │   └── boxes/         # one directory per box
│   │       └── registry.js  # import.meta.glob("./*/index.vue")
│   ├── index.html
│   ├── package.json
│   └── package-lock.json  # committed, so the install is reproducible
└── backend/               # FastAPI service
    ├── app/
    │   ├── main.py        # FastAPI app; mounts shell routers, then box modules from BOXES
    │   ├── catalog.py     # DOMAINS + BOXES registries — the sidebar's source of truth
    │   ├── routers/       # shell endpoints only: catalog, health
    │   ├── boxes/         # one module per box with a backend, named after its slug
    │   └── schemas/       # shell-level Pydantic models only; a box keeps its own models
    ├── tests/             # added by the first box that persists data (none in Phase 0)
    ├── pyproject.toml     # dependencies, managed by uv
    ├── .python-version    # committed; pins the interpreter for uv
    └── uv.lock            # committed, so the env is reproducible
```

**Convention that matters:** a box owns one directory under `frontend/src/boxes/` and (if it has a backend) one module under `backend/app/boxes/`. Its only edit to a shared file is its entry in `catalog.py`. The wiring follows from the slug: `main.py` mounts `app/boxes/<slug_with_underscores>.py` for every box with `has_api=True`, and `boxes/registry.js` finds `boxes/<slug>/index.vue` with Vite's `import.meta.glob`. See `SPEC.md` §3 and §6.

**Shell and boxes are kept in separate packages on purpose.** `app/routers/` holds the shell's own endpoints (catalog, health); `app/boxes/` holds only box modules. If they shared one folder, a box with slug `catalog` or `health` would make the startup loop load the shell's module instead of the box's. The mirror image on the frontend is `src/components/` and `src/pages/` (shell) versus `src/boxes/` (boxes).

Box folders are **flat and slug-keyed**; they deliberately do not mirror the domain taxonomy. A box's domain lives in `catalog.py`, so reclassifying it is a one-field edit rather than a directory move plus import rewrites.

---

## 5. How the pieces talk

**Development**

```
browser → localhost:5173 (Vite dev server)
             │
             ├── app assets, HMR
             └── /api/* ──proxy──→ localhost:8000 (Uvicorn → FastAPI)
```

Vite's dev proxy forwards `/api/*` to the backend. One origin from the browser's point of view, so **no CORS configuration is needed in Phase 0**. If the frontend is ever served from a different origin than the API, that changes — see open question #12 in `INTENT.md`.

**The Phase 0 contract**

| Endpoint | Purpose | Request → 200 response |
|---|---|---|
| `GET /api/domains` | The six learning domains | → `[{ id, title, blurb, order }]` |
| `GET /api/boxes` | List boxes for the sidebar | → `[{ slug, title, description, domain, subdomain, status, has_api }]` |
| `GET /api/health` | Liveness check | → `{ "status": "ok" }` |
| `POST /api/echo` | The "Hello / Echo" box — proves the full round trip | `{ text }` → `{ text, length, received_at }` |

**Errors.** Validation failures return HTTP 422 with **FastAPI's default body**, `{ "detail": [{ "loc", "msg", "type", … }] }`. The frontend relies on that shape (it shows `detail[0].msg`), so it is part of the contract: replacing FastAPI's error handler is a contract change. Field rules for each endpoint are in `SPEC.md` §4.4.

The frontend renders the sidebar from `GET /api/boxes` rather than a hard-coded array, so registering a box is a backend data change.

`GET /api/domains` ships in Phase 0 even though the sidebar does not group by domain yet. Every box carries its `domain` from the first commit, which makes switching the sidebar from a flat list to domain groups a frontend-only change with no data migration — see open question #13 in `INTENT.md`. `status` is `planned`, `building`, or `done`, so the sidebar can show the roadmap and not only what is finished.

---

## 6. Testing — deferred, with a trigger — **Decided** (2026-12-10)

No tests in Phase 0 or for the "Hello / Echo" box — the shell is small enough to verify by looking at it. **From the first box that persists data onward, tests are part of "done"**, on the grounds that stored data can be silently corrupted in a way a rendered page cannot. Writing them is treated as that box's second lesson, not as overhead. Resolved as open question #9 in `INTENT.md`.

- **Backend:** `pytest` with FastAPI's `TestClient`. Test endpoints through HTTP, not internal functions.
- **Frontend:** `Vitest` with `@vue/test-utils`. Test behaviour users can observe, not implementation details.
- **End-to-end:** Playwright, if and when there is a flow worth protecting.

---

## 7. Tooling and environment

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

## 8. Explicitly out of scope for now

Named so that "we haven't got there yet" is never confused with "we forgot".

Docker / Compose · CI pipelines · authentication and authorisation · Postgres or any hosted database · Redis or caching · background job queues (Celery, ARQ) · server-side rendering (Nuxt) · monorepo tooling · observability and metrics · hosting and domains · Kubernetes.

Each of these is a legitimate future box. None belongs in Phase 0.

---

## 9. Decision log

Append a row when a status changes from _Open_/_Proposed_ to _Decided_, or when something is replaced.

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
