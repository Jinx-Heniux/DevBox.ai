# Tech Stack: DevBox.ai

> Companion to [`intent.md`](./intent.md). This file records **what we use and why**. Update it whenever a dependency, tool, or version decision enters or leaves the project.
>
> **Nothing is installed yet.** Everything below marked _Decided_ is a commitment; _Proposed_ is a default we will adopt unless a reason appears; _Open_ is an unresolved question tracked in `intent.md`.

---

## 1. At a glance

| Layer | Choice | Status |
|---|---|---|
| Frontend framework | Vue 3 (Composition API, `<script setup>`) | **Decided** |
| Frontend build tool | Vite | Proposed |
| Frontend language | TypeScript _or_ JavaScript | **Open** |
| Routing | Vue Router 4 | Proposed |
| State management | none (component state only) | **Decided for Phase 0** |
| Styling | plain CSS + CSS custom properties | Proposed |
| HTTP client | `fetch` (native) | Proposed |
| Backend framework | FastAPI | **Decided** |
| Backend language | Python 3.12 | **Decided** |
| ASGI server | Uvicorn | Proposed |
| Validation / schemas | Pydantic v2 (via FastAPI) | Proposed |
| Python env + packages | `venv` + `pip` _or_ `uv` | **Open** |
| Database | none in Phase 0 → SQLite when needed | **Decided for Phase 0** |
| Testing (frontend) | Vitest | Proposed, deferred |
| Testing (backend) | pytest + `httpx` / `TestClient` | Proposed, deferred |
| Version control | Git + GitHub | **Decided** |
| CI | GitHub Actions | Deferred |
| Containers | Docker | Deferred |
| Deployment | undecided | **Open** |
| AI coding agent | Claude Code | **Decided** |

---

## 2. Frontend

### Vue 3 — **Decided**

The framework for the SPA shell and every box's UI.

- Use the **Composition API** with `<script setup>` — this is current idiomatic Vue, and skills transfer to React hooks more readily than the old Options API.
- **Why Vue over React/Svelte/Angular:** single-file components keep template, logic, and style in one readable unit; the learning curve is gentle; the official router and state libraries mean fewer ecosystem decisions to make while learning.

### Vite — _Proposed_

Dev server and build tool. Effectively the default for new Vue projects (`npm create vue@latest`). Gives instant hot-module reload and a dev proxy, which we use to forward `/api/*` to FastAPI so the browser sees one origin and CORS stays out of Phase 0.

### TypeScript vs. JavaScript — **Open**

Tracked as open question #1 in `intent.md`.

- **TypeScript** — types on API responses catch frontend/backend drift at build time; more friction while learning; the industry default for new projects.
- **JavaScript** — fewer moving parts, faster to a working screen.

_Leaning TypeScript_, on the grounds that learning the harder thing is the point. Decide before scaffolding — switching later means touching every file.

### Vue Router 4 — _Proposed_

Each box gets a route (`/box/:slug`), so selecting one from the sidebar changes the URL. Makes links shareable and reloads behave correctly, which hand-rolled conditional rendering does not.

### State management — **none in Phase 0**

Component-local state plus props/events is sufficient for a sidebar and a content pane. **Pinia** is the Vue-native choice if and when shared cross-box state appears. Adding it before then is boilerplate without benefit.

### Styling — _Proposed: plain CSS_

Scoped CSS in single-file components, with CSS custom properties for a small design-token set (colours, spacing, font sizes) so a later theme switch is a variable change.

- **Why not Tailwind/a component library yet:** writing the sidebar layout by hand with flexbox/grid teaches layout; a library would hide exactly the thing worth learning. A UI library becomes reasonable once a box needs complex widgets (data tables, date pickers) — revisit then.

### HTTP — _Proposed: native `fetch`_

No `axios` until something concretely needs it (interceptors, upload progress). `fetch` is in the platform and is what the knowledge transfers to.

---

## 3. Backend

### FastAPI — **Decided**

The JSON API.

- **Why:** Pydantic models give request/response validation for free; OpenAPI docs are generated automatically at `/docs`, which doubles as a hand-testing UI; async support is built in for a later WebSockets box; the type-hint-driven style teaches modern Python.

### Python 3.12 — **Decided**

3.12.3 is installed on the dev machine. Target 3.12+; use modern syntax (`list[str]`, `X | None`, `match`) rather than legacy `typing` equivalents.

### Uvicorn — _Proposed_

The ASGI server. `uvicorn app.main:app --reload` for development. A production server choice (Gunicorn + Uvicorn workers, or similar) is deferred along with deployment.

### Pydantic v2 — _Proposed_

Arrives with FastAPI. Used for request bodies and response models. Response models are not optional decoration — they are what makes the OpenAPI schema (and therefore the frontend's contract) accurate.

### Environment and package management — **Open**

Tracked as open question #4 in `intent.md`. `uv` is not currently installed on the machine.

- **`venv` + `pip` + `requirements.txt`** — stdlib, zero install, universally understood, the thing every Python tutorial assumes.
- **`uv`** — far faster, single tool for Python versions + envs + packages, `pyproject.toml`-based; where the ecosystem is heading.

_Leaning `venv` + `pip` for Phase 0_ (learn the fundamentals first), with a later migration to `uv` as a small, instructive task in its own right.

### Persistence — **none in Phase 0**

The Phase 0 sidebar list is a hard-coded Python list. The first box that needs storage introduces **SQLite** (zero-config, single file, no server), accessed via **SQLModel** or **SQLAlchemy 2.x** — decided at that time. Postgres is the natural next step if a box ever justifies it.

---

## 4. Repository layout

Planned shape for Phase 0. One repo, two clearly separated apps.

```
DevBox.ai/
├── AGENTS.md              # standing instructions for the AI coding agent
├── README.md              # how to run it (to be written in Phase 0)
├── docs/
│   ├── intent.md          # what we're building and why
│   ├── TECH_STACK.md      # this file
│   └── STATUS.md          # what's actually done
├── frontend/              # Vue + Vite SPA
│   ├── src/
│   │   ├── components/    # shared UI (Sidebar, Layout)
│   │   ├── boxes/         # one directory per sub-project
│   │   ├── router/
│   │   └── main.{ts,js}
│   ├── index.html
│   └── package.json
└── backend/               # FastAPI service
    ├── app/
    │   ├── main.py        # app factory, router registration
    │   ├── routers/       # one module per box
    │   └── schemas/       # Pydantic models
    ├── tests/
    └── requirements.txt   # or pyproject.toml
```

**Convention that matters:** a box owns one directory under `frontend/src/boxes/` and (if it has a backend) one module under `backend/app/routers/`. Nothing else should need to change to add or remove one — except its registration entry.

---

## 5. How the pieces talk

**Development**

```
browser → localhost:5173 (Vite dev server)
             │
             ├── app assets, HMR
             └── /api/* ──proxy──→ localhost:8000 (Uvicorn → FastAPI)
```

Vite's dev proxy forwards `/api/*` to the backend. One origin from the browser's point of view, so **no CORS configuration is needed in Phase 0**. If the frontend is ever served from a different origin than the API, that changes — see open question #12 in `intent.md`.

**The Phase 0 contract**

| Endpoint | Purpose |
|---|---|
| `GET /api/projects` | List boxes for the sidebar: `[{ slug, title, description }]` |
| `GET /api/health` | Liveness check |
| `POST /api/echo` | The "Hello / Echo" box — proves the full round trip |

The frontend renders the sidebar from `GET /api/projects` rather than a hard-coded array, so registering a box is a backend data change.

---

## 6. Testing — _deferred, with a trigger_

No tests in Phase 0. From the first box that persists data onward, tests are part of "done" (open question #9 in `intent.md`).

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
| Git | 2.43.0 installed | Remote on GitHub |
| Editor | user's choice | — |
| AI agent | Claude Code | Primary implementer; see `AGENTS.md` |

**Code quality tooling** — deferred but expected soon, since consistent formatting matters more when an agent is generating most of the code:

- Frontend: ESLint + Prettier (both included in the `npm create vue@latest` scaffold).
- Backend: **Ruff** for linting and formatting (one fast tool replacing Black + isort + Flake8).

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
