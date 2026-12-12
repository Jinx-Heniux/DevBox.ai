# Spec: DevBox.ai MVP

> **Superseded 2026-12-12.** Written for the earlier "boxes" design. The intent is now an application marketplace (`INTENT.md`, `PROMPT_LOG.md` #014). The visual design (§5) and the general Vue/FastAPI conventions still largely apply; everything about boxes, domains, `catalog.py`-driven code mounting and the box API does not. To be rewritten for the new Phase 0 before scaffolding.

> Companion to [`INTENT.md`](./INTENT.md) (why) and [`TECH_STACK.md`](./TECH_STACK.md) (with what). This file says **what the MVP does and how it is built**. Visual rules come from the project `brand` skill (`.claude/skills/brand`).
>
> **MVP means Phase 0 — the shell**, as defined in `INTENT.md` → "Proposed outcome". Nothing past Phase 0 is specified here.
>
> Status: Reviewed by the author, 2026-12-11. Ready for scaffolding.

---

## Concerns

Raised when the spec was drafted and settled by the author on 2026-12-11. The decision is recorded under each so the reasoning stays visible.

### Settled

1. **Adding a box touched three shared files, not one.** As first drafted, a box with a backend needed its entry in `backend/app/catalog.py`, an `include_router` line in `backend/app/main.py`, and an entry in a frontend registry mapping the slug to its Vue component. `TECH_STACK.md` §4 says only `catalog.py` should change. **Decided:** question 7 revisited. The catalog drives everything: `main.py` mounts box routers by looping over `BOXES`, and the frontend finds box components by folder name. Adding a box is its folders plus one catalog entry (§6). Per-box manifest files and keeping three explicit edits were the alternatives not taken.

2. **White text on Cerulean and Raspberry fails WCAG AA.** The brand pairs both with white text, but the contrast is 3.96:1 (Cerulean) and 3.62:1 (Raspberry); AA needs 4.5:1 for normal-size text. **Decided:** use darker fills, `#0C617D` (6.95:1) and `#C8113D` (5.83:1), wherever white text is smaller than 18.66px bold or 24px regular; keep the brand values for large text, icons and non-text marks.

3. **Six domains, five brand colours.** **Decided:** domains are not colour-coded in the MVP; domain is a neutral monospace label. The question comes back when the sidebar groups by domain (question 13, at about eight boxes).

4. **Naming drift: "projects" vs "boxes".** **Decided:** the endpoint is renamed from `GET /api/projects` to `GET /api/boxes` so it matches `BOXES`, `/box/:slug` and `boxes/`. Applied across `INTENT.md`, `TECH_STACK.md`, `STATUS.md` and this file.

5. **What goes in the catalog on day one.** **Decided:** only `hello-echo` (status `done`). The UI supports `planned` boxes, but none are listed, because the candidates in `INTENT.md` are not committed to and question 6 is deferred.

6. **Fonts load from Google Fonts at runtime.** A third-party request per page load and system fallback fonts when offline; the alternative was self-hosting through `@fontsource/*`. **Decided:** Google Fonts `<link>`, no npm dependency.

7. **Dark mode is not in `INTENT.md`.** **Decided:** follow the operating system setting (`prefers-color-scheme`), no manual toggle.

8. **Text shades for the bright colours.** The brand gives no values. **Decided:** the values in §5.3, each clearing 4.5:1.

9. **Phone width is not mentioned in `INTENT.md`.** **Decided:** a stacked layout below 768px; no hamburger menu.

---

## 1. Scope

### In

- A Vue SPA with a persistent left sidebar and a main content area.
- A FastAPI backend serving the catalog of domains and boxes, a health check, and the echo endpoint.
- One box, **Hello / Echo**, that proves the full request path.
- A home page, a placeholder page for boxes not built yet, and a not-found page.
- A `README.md` that gets a newcomer from clone to running app.

### Out

Everything listed in `TECH_STACK.md` §8, plus: tests (question 9), sidebar grouping by domain (question 13), a theme toggle, search, user accounts, persistence of any kind.

---

## 2. Requirements

IDs are stable so they can be cited in commits and reviews.

### 2.1 Functional

| ID | Requirement |
|---|---|
| FR-1 | The app shows a left sidebar on every page, listing every box in the catalog. |
| FR-2 | The sidebar list comes from `GET /api/boxes`. The frontend holds no hard-coded box list. |
| FR-3 | Each sidebar item shows the box title and its status (`planned`, `building`, `done`). |
| FR-4 | Selecting a box navigates to `/box/:slug` and renders that box in the main area. The selected item is visibly marked. |
| FR-5 | Reloading the browser on `/box/:slug`, or opening that URL directly, shows the same box. |
| FR-6 | A box page shows a header with the box title, description, domain and sub-domain. |
| FR-7 | A box whose status is not `done`, or which has no frontend component, shows a placeholder: title, description, status, and the sentence "This box has not been built yet." |
| FR-8 | An unknown slug shows a not-found page that names the slug and links home. The sidebar stays visible. |
| FR-9 | `/` shows a home page: what DevBox.ai is, how many boxes exist, and a prompt to pick one from the sidebar. |
| FR-10 | If the catalog request fails, the sidebar shows "Could not load boxes." and a **Try again** button. The rest of the page still renders. |
| FR-11 | `GET /api/domains` returns the six domains from `INTENT.md` in their defined order. The MVP UI does not use it yet (it exists so grouping needs no API change). |
| FR-12 | `GET /api/health` returns `{"status": "ok"}`. |
| FR-13 | **Hello / Echo:** the user types text and presses **Send**. The page shows what the backend returned: the text, its length, and the time the backend received it. |
| FR-14 | Echo input is 1–500 characters after trimming. The Send button is disabled for empty input; the backend rejects invalid input with HTTP 422 and the box shows the reason inline. |
| FR-15 | While a request is in flight, the Send button shows "Sending…" and is disabled. |
| FR-16 | OpenAPI docs are available at `http://localhost:8000/docs`. |

### 2.2 Non-functional

| ID | Requirement |
|---|---|
| NFR-1 | Runs locally on WSL2 with no paid services and no accounts. |
| NFR-2 | One command starts each side: `npm run dev` in `frontend/`, `uv run uvicorn app.main:app --reload` in `backend/` (both documented in `README.md`). |
| NFR-3 | The browser talks to one origin (Vite on 5173), which proxies `/api/*` to 8000. No CORS configuration. |
| NFR-4 | Every response body is declared with a Pydantic response model, so `/docs` is the accurate contract. |
| NFR-5 | Removing a box (its folders and its catalog entry, see §6) leaves the shell and other boxes working. No shared file other than `catalog.py` names a box. |
| NFR-6 | Text meets WCAG AA contrast (4.5:1 normal, 3:1 large) in both themes. All controls are keyboard-reachable with a visible focus ring. |
| NFR-7 | No horizontal page scroll at widths down to 360px. |
| NFR-8 | The author can explain every file. Anything that cannot be explained is removed (`INTENT.md` → "Comprehensibility over cleverness"). |

### 2.3 Acceptance

Phase 0 is done when, on a fresh clone, following only `README.md`:

1. Both servers start with one command each.
2. `http://localhost:5173` shows the sidebar with **Hello / Echo** marked `done`.
3. Clicking it changes the URL to `/box/hello-echo`, and sending "hello" shows "hello", length 5, and a timestamp from the backend.
4. Reloading on that URL shows the same box.
5. `http://localhost:5173/box/nope` shows the not-found page.
6. Stopping the backend and reloading shows the sidebar error with **Try again**; restarting the backend and pressing it restores the list.
7. `http://localhost:8000/docs` lists all four endpoints.

---

## 3. Architecture

```
browser ──► localhost:5173  Vite dev server
              ├─ SPA assets (Vue, Vue Router)
              └─ /api/* ──proxy──► localhost:8000  Uvicorn → FastAPI
                                     ├─ routers/catalog.py    GET /api/domains, /api/boxes   ┐ shell
                                     ├─ routers/health.py     GET /api/health               ┘
                                     └─ boxes/hello_echo.py   POST /api/echo                ← a box;
                                          ▲                      mounted because its BOXES entry has has_api=True
                                   catalog.py  (DOMAINS, BOXES — plain lists)
```

The catalog is the single source of truth for what boxes exist, and the only shared file that names a box. Everything else finds a box by convention from its slug:

| Side | Convention | Found by |
|---|---|---|
| Backend | `backend/app/boxes/<slug with - → _>.py`, exporting `router` | `main.py` loops over `BOXES` where `has_api` is true and imports the module with `importlib` |
| Frontend | `frontend/src/boxes/<slug>/index.vue` | `boxes/registry.js` uses Vite's `import.meta.glob("./*/index.vue")` and keys the result by folder name |

Mismatches are handled on purpose. A box marked `has_api` with no router module stops the backend at startup with an `ImportError` naming the module — loud, early, and obvious. A box with no frontend component shows the placeholder (FR-7). A box module or component folder with no catalog entry is simply never reached.

Shell code and box code live in separate folders on both sides — `app/routers/` versus `app/boxes/` in the backend, `components/` and `pages/` versus `boxes/` in the frontend — so a box slug can never collide with a shell module. A box called `health` would load `app/boxes/health.py`, not the health check.

---

## 4. Backend design

### 4.1 Files

```
backend/
├── pyproject.toml          # fastapi, uvicorn[standard]; dev: ruff
├── uv.lock
└── app/
    ├── main.py             # FastAPI(); mounts shell routers, then loops BOXES for box modules
    ├── catalog.py          # DOMAINS and BOXES as lists of Pydantic models
    ├── schemas/
    │   └── catalog.py      # Domain, Box, Status
    ├── routers/            # shell endpoints only
    │   ├── catalog.py      # /api/domains, /api/boxes
    │   └── health.py       # /api/health
    └── boxes/              # one module per box with a backend
        └── hello_echo.py   # /api/echo — owns its own request/response models
```

A box's request and response models live in the box's own module in `app/boxes/`, not in `schemas/`, so deleting the box deletes its models too. `schemas/` holds only shell-level models.

### 4.2 Models

```python
Status = Literal["planned", "building", "done"]

class Domain(BaseModel):
    id: str          # "cs", "se", "ai-data", "cloud", "it-sec", "craft"
    title: str
    blurb: str
    order: int

class Box(BaseModel):
    slug: str        # kebab-case; equals the URL segment and the frontend folder name
    title: str
    description: str # one sentence, shown in the sidebar tooltip and box header
    domain: str      # must match a Domain.id
    subdomain: str   # must be one of that domain's sub-domains in INTENT.md
    status: Status
    has_api: bool = False  # true → main.py mounts app/boxes/<slug_with_underscores>.py
```

The mounting loop in `main.py` is the whole mechanism, and it should stay this short:

```python
for box in BOXES:
    if box.has_api:
        module = importlib.import_module(f"app.boxes.{box.slug.replace('-', '_')}")
        app.include_router(module.router, prefix="/api")
```

`catalog.py` checks at import time that every `Box.domain` exists in `DOMAINS` and that slugs are unique, and raises on startup if not. That is two `assert`-style checks, not a framework.

### 4.3 Seed data

`DOMAINS`, in order:

| order | id | title | blurb |
|---|---|---|---|
| 1 | `cs` | Computer Science | How computers and networks work underneath. |
| 2 | `se` | Software Engineering | Writing, structuring and shipping software. |
| 3 | `ai-data` | AI & Data | Storing, analysing and learning from data. |
| 4 | `cloud` | Cloud | Running software on other people's computers. |
| 5 | `it-sec` | IT & Security | Operating systems and keeping them safe. |
| 6 | `craft` | Practice & Craft | How this project itself is built. |

`BOXES`:

| slug | title | description | domain | subdomain | status | has_api |
|---|---|---|---|---|---|---|
| `hello-echo` | Hello / Echo | Send text to the backend and see it come back. | `se` | Architecture & Design | `done` | `true` |

### 4.4 Endpoints

| Method and path | Request | 200 response | Errors |
|---|---|---|---|
| `GET /api/health` | — | `{"status": "ok"}` | — |
| `GET /api/domains` | — | `list[Domain]`, sorted by `order` | — |
| `GET /api/boxes` | — | `list[Box]`, in catalog order | — |
| `POST /api/echo` | `{"text": str}` | `{"text": str, "length": int, "received_at": str}` | 422 |

Echo rules: `text` is trimmed, then must be 1–500 characters (Pydantic `Field(min_length=1, max_length=500)` after a strip validator). `length` counts characters of the trimmed text. `received_at` is ISO 8601 in UTC, e.g. `2026-12-11T10:42:07Z`.

Errors use FastAPI's default 422 body. The frontend reads `detail[0].msg` for the inline message.

---

## 5. Frontend design

### 5.1 Files

```
frontend/src/
├── main.js                 # createApp, router, global CSS import
├── App.vue                 # AppLayout
├── api.js                  # getBoxes(), postEcho(text) — thin fetch wrappers
├── styles/
│   └── tokens.css          # colours, type, spacing; light + dark
├── router/
│   └── index.js            # routes below
├── components/
│   ├── AppLayout.vue       # sidebar + main grid
│   ├── AppSidebar.vue      # wordmark, box list, error state
│   ├── StatusBadge.vue
│   └── BoxHeader.vue       # title, description, domain · sub-domain
├── pages/
│   ├── HomePage.vue
│   ├── BoxPage.vue         # looks up slug, renders component or placeholder
│   └── NotFoundPage.vue
└── boxes/
    ├── registry.js         # import.meta.glob("./*/index.vue") → { slug: loader }
    └── hello-echo/
        └── index.vue
```

### 5.2 Routes and data flow

| Path | Component | Notes |
|---|---|---|
| `/` | `HomePage` | |
| `/box/:slug` | `BoxPage` | |
| `/:pathMatch(.*)*` | `NotFoundPage` | |

- `App.vue` fetches `GET /api/boxes` once on mount and passes the list to `AppSidebar` and to pages as a prop. No store (state stays component-local, per question 3).
- `BoxPage` finds the box by slug in that list. Not in the list → render `NotFoundPage`. In the list but not `done`, or no `boxes/<slug>/index.vue` → placeholder (FR-7). Otherwise render the component from `registry.js` via `defineAsyncComponent`, so each box is a separate chunk.
- While the catalog is loading, the sidebar shows three grey placeholder rows and `BoxPage` shows nothing. No spinner.
- `api.js` throws on non-2xx; callers catch and show their own message.

### 5.3 Visual design

All values live as custom properties in `tokens.css`. Components never use a raw hex value.

**Type** — from Google Fonts, loaded with one `<link>` in `index.html` (with `preconnect` and `display=swap`).

| Token | Font | Fallback | Used for |
|---|---|---|---|
| `--font-sans` | Instrument Sans 400, 500, 600 | `system-ui, sans-serif` | Everything by default |
| `--font-serif` | Instrument Serif 400 italic | `Georgia, serif` | The tagline only |
| `--font-mono` | JetBrains Mono 400 | `ui-monospace, monospace` | Slugs, domain IDs, echo output, length, timestamps |

Sizes: 13 (badge, label), 15 (body, sidebar items), 20 (box description), 28 (page title), 36 (home heading). Line height 1.5 for body, 1.2 for headings. Weights: 400 body, 500 sidebar items and buttons, 600 headings.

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

Ratios are measured against `--bg`, the harder of the two surfaces.

**Status badges** — three things side by side, so they take the brand's first three colours as fills, with Midnight text in both themes:

| Status | Fill | Text | Contrast |
|---|---|---|---|
| `done` | Sea Green `#06D6A0` | Midnight | 6.4:1 |
| `building` | Marigold `#FFC145` | Midnight | 7.5:1 |
| `planned` | Coral `#F78C6B` | Midnight | 5.1:1 |

Badges are pills: 13px, weight 500, 2px × 8px padding, lowercase label.

**Layout**

- Page: CSS grid, `264px 1fr`, 16px gap, 16px outer padding, on `--bg`.
- Sidebar: a `--panel` card, 12px radius, no outline, full viewport height minus padding, `position: sticky`. Top: the wordmark "DevBox.ai" (20px, 600) and below it the tagline *A shelf of small experiments* in `--font-serif`. Then the box list.
- Sidebar item: 8px radius, 8px × 12px padding, title on the left, status badge on the right. Hover: `--bg` fill. **Active:** Sea Green at 18% opacity as a fill, text weight 600. No border on any edge (brand rule).
- Main: a `--panel` card, 12px radius, 32px padding, content capped at 760px.
- Below 768px: single column. The sidebar becomes a non-sticky card above the main card, and its list wraps into rows.
- Spacing scale: 4, 8, 12, 16, 24, 32, 48.

**Controls**

- Primary button (Send): `--primary` fill, `--on-primary` text, 8px radius, 10px × 16px padding, weight 500. Disabled: 40% opacity.
- Text input: `--bg` fill, no border, 8px radius, 10px × 12px padding. Focused: focus ring.
- Focus ring on every control: 2px solid `--info` outline with 2px offset.
- Echo result: a card in `--bg` with the returned text in `--font-mono`, and `length 5 · received 10:42:07 UTC` below in `--ink-muted` mono.
- Inline error: `--alert` text, 15px, directly under the input.

No gradients, no shadows, no single-edge borders, no full-width rule at the top of the page.

### 5.4 Copy

Plain business English, short labels, no exclamation marks.

| Place | Text |
|---|---|
| Home heading | DevBox.ai |
| Home body | Small, self-contained projects, each teaching one idea. Pick one from the sidebar. |
| Home count | 1 box so far. / N boxes so far. |
| Placeholder | This box has not been built yet. |
| Not found | There is no box called `nope`. · Back to home |
| Sidebar error | Could not load boxes. · Try again |
| Echo label / button | Text to send · Send · Sending… |
| Echo empty result | Nothing sent yet. |

---

## 6. Adding and removing a box

**To add** a box with slug `my-box`:

1. Create `frontend/src/boxes/my-box/index.vue`.
2. If it has a backend: create `backend/app/boxes/my_box.py` exporting `router`.
3. Add a `Box(...)` entry to `BOXES` in `backend/app/catalog.py`, with `has_api=True` if step 2 applies.

Step 3 is the only edit to a shared file. A box can be listed as `planned` with only step 3 done (and `has_api` false); it then shows the placeholder.

**To remove** it: delete its frontend folder and backend module, and its catalog entry. Removing only the entry hides the box without deleting its code.

---

## 7. Build order

Each step is meant to fit one review sitting, and matches "Next up" in `STATUS.md`.

1. Install `uv`.
2. Scaffold `backend/` with `GET /api/health`.
3. `catalog.py`, schemas, `GET /api/domains`, `GET /api/boxes`.
4. Scaffold `frontend/` (Vue 3 + Vite, JavaScript, ESLint + Prettier, Vue Router), with the Vite proxy and `tokens.css`.
5. Layout, sidebar, home, not-found and placeholder pages.
6. Hello / Echo, both sides.
7. `README.md`; run the acceptance list in §2.3.

---

## 8. Traceability

| `INTENT.md` says | Covered by |
|---|---|
| Sidebar + content SPA, URL reflects the box | FR-1, FR-4, FR-5 |
| Sidebar served by the backend | FR-2, FR-11 |
| Hello / Echo proves the request path | FR-13 – FR-15 |
| `/docs` available | FR-16 |
| One-command startup, newcomer can follow README | NFR-2, §2.3 |
| Self-contained and removable boxes | NFR-5, §6 |
| `status` shows the roadmap | FR-3, FR-7 |
| Flat sidebar until ~8 boxes | §5.3 (no grouping), FR-11 |
| No state library, database, auth, Docker | §1 Out, §5.2 |
