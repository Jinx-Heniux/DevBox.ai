# Intent: DevBox.ai

> Status: Draft — living document. Update this file when the intent changes, not when the code changes (that's `STATUS.md`).
>
> Follows Anthropic's intent template — *Intent · Problem · Proposed outcome · Affected users and systems · Constraints · Open questions* — in that order, with two local changes: **Success criteria** is added before the questions, and **Open questions** is renamed **Questions and answers** because resolved questions stay in the document rather than being deleted.

## Intent

Build **DevBox.ai**, a personal learning platform: a single-page web application with a left sidebar that hosts a growing collection of small, self-contained sub-projects ("boxes"). Each box is a small, hands-on project that teaches **one idea** — an algorithm, a protocol, a model, a deployment, a control. Every box belongs to exactly one of the six domains below; its sub-domain is a label on the box, not a level in the sidebar.

The subject is **computing as a whole**, not web development. The Vue + FastAPI shell is the delivery vehicle, not the syllabus.

The application itself is the first lesson. Every later box is added to a shell that already exists, so the cost of starting the *next* experiment stays near zero.

Equally important: the entire lifecycle — requirements, design, implementation, testing, review, documentation — is carried out through an **AI-native SDLC**, with an **AI agent** as the primary implementer and the human as the director, reviewer, and decision-maker. Learning *how to work this way* is a first-class goal, not a side effect.

**On terminology.** This document says "AI agent", not "AI coding agent" or "AI assistant". The agent works in two modes and both matter: **implementer** (acts on the repo — writes code, runs commands, edits docs) and **tutor/reviewer** (explains a concept, critiques a design, challenges a wrong answer). Several domains below have little code to write and are almost entirely the second mode. "Assistant" is too passive for the first; "coding agent" excludes the second. A specific tool is named only in `TECH_STACK.md`, which is where tool decisions are recorded and revised.

## Problem

Learning software engineering by reading tutorials produces knowledge that evaporates. Typical failure modes:

1. **Tutorial sprawl.** Each new technology means a new throwaway repo, new boilerplate, new setup. Most of the effort goes into scaffolding, not into the thing being learned, and nothing accumulates.
2. **No shared context.** A React tutorial, a FastAPI tutorial, and a Postgres tutorial never meet. The integration — the part that is actually hard and actually valuable — is never practiced.
3. **No feedback loop.** Code written for a tutorial is never reviewed, never refactored, never maintained. Mistakes are not surfaced, so habits do not improve.
4. **AI-assisted work is unpracticed.** Working effectively with AI agents is a distinct skill — writing intent, scoping tasks, reviewing generated output, keeping an agent's context accurate. There is no safe, low-stakes venue to build that skill deliberately.

What is missing is a **single durable home** where each new technology is added as a module next to everything learned before, and where the act of building is itself a rehearsal of AI-assisted engineering.

## Proposed outcome

### Phase 0 — the shell (first deliverable)

A small, working, end-to-end application:

- **Frontend**: a Vue SPA with a persistent left sidebar listing available sub-projects, and a main content area that renders the selected one. Client-side routing; the URL reflects the selected box so links are shareable and reload-safe.
- **Backend**: a FastAPI service exposing a JSON API, with auto-generated OpenAPI docs at `/docs`.
- **Integration**: the sidebar's contents are served by the backend (`GET /api/domains`, `GET /api/boxes`), so adding a box is a data change rather than a frontend rewrite. One trivial end-to-end box ships with it — a "Hello / Echo" box that posts input to the backend and renders the response — proving the full request path works.
- **Repo hygiene**: one repository, clear `frontend/` and `backend/` separation, a documented one-command local startup for each, and `docs/` kept current.

Phase 0 is done when a newcomer can clone the repo, follow the README, see the sidebar in a browser, click a box, and watch a real response come back from FastAPI.

### The domains

Everything computer-related, split six ways. Sub-domains are labels on a box, never levels in the sidebar.

| ID | Domain | Sub-domains |
|---|---|---|
| `cs` | Computer Science | Theoretical Foundations · Systems & Hardware · Networking & Protocols · Distributed Systems |
| `se` | Software Engineering | Programming · Architecture & Design · Quality & Delivery · Interfaces & UX |
| `ai-data` | AI & Data | Data Engineering · Data Science · Artificial Intelligence · Machine Learning |
| `cloud` | Cloud | Cloud Computing · Cloud Native · Platform & SRE |
| `it-sec` | IT & Security | IT Operations · Identity & Access · Cybersecurity |
| `craft` | Practice & Craft | AI-native SDLC · Prompting & context · Review & documentation |

`craft` is the project's own method treated as a subject. Without it, success criterion 2 has nowhere to live.

**Classification rules** — the taxonomy exists to make "what's next?" answerable, not to be correct:

- **One primary domain per box.** Chosen by what the box *teaches*, not what it *uses*. A chat box built on Kubernetes is still `cs` if the lesson is WebSockets.
- **Tiebreaks.** Theory and protocols → `cs`; running and administering the same thing → `it-sec`. A CI pipeline → `se`; the target it deploys to → `cloud`.
- **Coverage is not a goal.** An empty domain is a prompt, not a debt. Boxes are chosen because they're interesting, then classified — not commissioned to fill a cell.
- **The taxonomy is revisable.** Reclassifying a box is a one-field edit by design (see "Sidebar and box structure").

### Ongoing — the boxes

After the shell exists, each learning topic becomes a new box. Candidates (ordered loosely by increasing difficulty, not committed to):

| Box | Domain | What it teaches |
|---|---|---|
| Markdown notes | `se` | CRUD, persistence, forms, validation |
| Snippet manager | `ai-data` | Database modelling, search, pagination |
| Live chat / ticker | `cs` | WebSockets, streaming, async Python |
| Auth playground | `it-sec` | Sessions vs. JWT, password hashing, route guards |
| Chart dashboard | `ai-data` | Data visualisation, aggregation endpoints |
| File upload | `se` | Multipart handling, storage, background jobs |
| LLM playground | `ai-data` | Calling a model API, streaming responses, prompt design |
| Polyglot box | `se` | The same small service reimplemented in a second language (e.g. Go, Rust, TypeScript) for comparison |
| Big-O playground | `cs` | Complexity made visible — sort and search races on generated data |
| Deploy box | `cloud` | Hosting the app for real: separate origins, CORS, environment config (question 12) |
| Agent comparison | `craft` | The same box built twice by two different agents, diffed and written up |

### Sidebar and box structure

**Hierarchy lives in the data from day one; the sidebar stays flat until it hurts.** Every box records its domain from the first commit, but the sidebar renders one flat list until there are roughly eight boxes, then groups by domain — a frontend-only change with no data migration. Sub-domain never becomes a nav level, and **boxes never nest inside boxes**: at most two visual levels, domain then box.

**Folders stay flat and slug-keyed. They deliberately do not mirror the taxonomy.**

```
frontend/src/boxes/          backend/app/
├── hello-echo/              ├── main.py
├── markdown-notes/          ├── catalog.py      # DOMAINS + BOXES registries
└── big-o-playground/        ├── routers/        # shell endpoints only
    ↑ flat; slug == URL      └── boxes/          # one module per box
                                 ├── hello_echo.py
                                 └── markdown_notes.py
```

Reclassifying a box is then one field in `catalog.py`, not a directory move plus import rewrites — and the hard constraint "self-contained and removable" stays literally true.

| Endpoint | Returns |
|---|---|
| `GET /api/domains` | `[{ id, title, blurb, order }]` |
| `GET /api/boxes` | `[{ slug, title, description, domain, subdomain, status, has_api }]` |

`status` is `planned`, `building`, or `done`, so the sidebar shows the roadmap rather than only what is finished.

### Process outcome

A worked, documented example of an AI-native SDLC on a real (if small) codebase:

- Intent written before code (this document).
- Work scoped into tasks an agent can complete and a human can review in one sitting.
- `AGENTS.md` maintained as the agent's standing instructions; `docs/STATUS.md` maintained as the shared memory of what is actually built.
- Human review of every change — the goal is understanding, so *merged without being understood* counts as a failure.

## Affected users and systems

**Users**

- **Primary — the author (solo learner).** Writes intent, directs the agent, reviews and runs the code, decides what to learn next. Judged by the bar set in "Success criteria" below.
- **Secondary — future readers.** Anyone browsing the public repo for a worked example of an AI-native SDLC or a Vue + FastAPI starter. They should be able to understand the project from `docs/` alone.
- **Non-users.** No external end users, no customers, no production traffic. Nothing here needs to survive contact with the public internet.

**Systems**

- **Frontend app** — Vue SPA, built and served as static assets in production.
- **Backend service** — FastAPI (Python), serving the JSON API.
- **Persistence** — none in Phase 0. Introduced (SQLite first) by whichever box needs it first.
- **Version control / CI** — GitHub; CI added once there is something worth gating.
- **AI agent** — operates on the repo under the instructions in `AGENTS.md`, which is a tool-agnostic convention read by several agents. Currently Claude Code; the specific tool and model are recorded in `TECH_STACK.md`, not here, so that swapping it is a stack decision rather than an intent change.
- **Local dev environment** — WSL2 on Windows; Linux-compatible tooling and paths.
- **Hosting** — out of scope for Phase 0; revisited once there is something worth deploying.

## Constraints

**Hard**

- Frontend is **Vue**; backend is **FastAPI**. These are fixed for the shell so that learning effort goes into the boxes, not into re-litigating the foundation.
- The sidebar + content SPA layout is the app's defining shape. New boxes plug into it; they don't replace it.
- Each box must be **self-contained and removable** — deleting one must not break the shell or any other box.
- **Boxes do not nest.** The sidebar is at most two levels deep (domain, then box). A topic too large for one box becomes several sibling boxes, not a tree.
- Must run locally on WSL2 with no paid services required.

**Soft / guiding**

- **Start small, stay small.** Phase 0 ships the smallest thing that genuinely works end to end. No state management library, no database, no auth, no Docker until a box actually needs it.
- **Comprehensibility over cleverness.** If the author cannot explain a piece of code, it does not stay — even if it works.
- **One concept at a time.** A box should introduce one primary new idea, not five.
- **The map is not the territory.** The six domains exist to make "what should I learn next?" answerable. They are not a syllabus to complete, a progress bar, or a reason to build a box that does not interest the author.
- **Depth is chosen per box, before it starts.** Some topics deserve a quick taste and a move on; others deserve digging into the awkward edges. Neither is the default — the call is made when the box is scoped, and written down in that box's notes, so "finished" means something specific rather than "lost interest".
- **A task is whatever fits one sitting.** No fixed rule about whether a unit of work is a whole box or a single layer. The agent's task is as large as the author can review properly in one session; if a diff turns out too big to understand, that is a signal to split the *next* one, not to wave it through.
- **Documentation is part of done.** `docs/STATUS.md` is updated when work completes; `docs/TECH_STACK.md` is updated when a dependency enters or leaves.
- **Agent-friendly repo.** Conventional structure, explicit naming, instructions in `AGENTS.md`, so an agent arriving with no prior context can orient itself quickly.
- **Solo pace.** No deadlines. Progress is measured in boxes completed and understood.

## Success criteria

Four things, all of which should be true. They are listed in the order that matters: a repo full of code nobody understands fails criterion 1 no matter how good it looks.

1. **A shelf of boxes the author can still explain.** Not "boxes that run" — boxes whose workings could be sketched on a whiteboard months later, from memory, without reopening the code. Retained understanding is the actual output of this project; the running software is the by-product.
2. **Fluency at directing an agent.** By the end there should be a repeatable personal method for the AI-native SDLC: how to write intent, how to size a task, what to look for when reviewing generated code, how to keep an agent's context accurate. The boxes are the material; this is the subject.
3. **It is still alive.** The strongest signal that the shell did its job is that there is a new box months from now — because starting the next experiment stayed cheap. Durability beats any single deliverable.
4. **It is worth showing someone.** A public repo that a stranger could read and learn from: current docs, code that is clear rather than clever, and a visible worked example of AI-assisted engineering.

**Explicit non-goals.** Velocity, line count, box count for its own sake, feature completeness in any box, and production readiness. A box abandoned once its lesson was learned is a success, not a loose end.

## Questions and answers

Resolve as they become blocking; record the answers here rather than in chat history. Numbering is stable — a resolved question keeps its number and stays visible, so the reasoning behind a decision does not vanish the moment it is made.

### Resolved

**1. Frontend language — JavaScript.** _(2026-12-10)_ Plain JS, not TypeScript. Fewer moving parts and a faster route to a working screen; Vue's own documentation and tutorials assume it. This deliberately overrides the earlier lean toward TypeScript in `TECH_STACK.md`: the friction TS adds lands on *every* box, and Phase 0's job is to prove the shell works, not to fight the type checker. Migrating the app to TypeScript later becomes a box in its own right — and a better lesson than starting there, because the before-and-after is visible.

**2. UI styling — hand-written CSS.** _(2026-12-10)_ Scoped CSS in single-file components, with CSS custom properties for a small set of design tokens. Building the sidebar layout by hand with flexbox and grid teaches exactly the thing a utility framework or component library would hide. Tailwind or a component library (PrimeVue, Vuetify, Naive UI) is reconsidered only when a box genuinely needs complex widgets — data tables, date pickers — and when it is, adopting it is itself the lesson.

**3. State management — Pinia when state outlives a single box.** _(2026-12-10)_ `TECH_STACK.md` already records the trigger: component-local state plus props and events is sufficient for a sidebar and a content pane, and Pinia is the Vue-native choice "if and when shared cross-box state appears". Concretely, that means the first time state must be shared *between* boxes or survive navigation between them — realistically a session or token from the auth playground box. Before then it is boilerplate without benefit. The hard constraint that each box be self-contained and removable makes genuine cross-box state rare by design, so this may stay unneeded for a long time.

**4. Python environment manager — `uv`.** _(2026-12-10)_ Not `venv` + `pip`, despite the earlier lean. One tool for Python versions, environments and packages; `pyproject.toml`-based; fast enough that environment management stops being a thing to think about. It is where the ecosystem is heading, and the concepts underneath (virtual environments, lockfiles, dependency resolution) are learned either way. Needs installing on the dev machine before backend scaffolding starts.

**7. Box registration — the catalog drives everything.** _(2026-12-10, revised 2026-12-11)_ `backend/app/catalog.py` holds two plain lists, `DOMAINS` and `BOXES`, and is the sidebar's single source of truth, served by `GET /api/domains` and `GET /api/boxes`. It is also the **only shared file that names a box**. Everything else is found from the slug by convention: `main.py` loops over `BOXES` and mounts `app/boxes/<slug>.py` for each box with `has_api`, and the frontend picks up `src/boxes/<slug>/index.vue` by folder name. Adding a box is its own folders plus one catalog entry; deleting it is the reverse.

_Why revised:_ the 2026-12-10 answer said adding a box was "one entry", but drafting `SPEC.md` showed it actually took three shared edits — the catalog entry, an `include_router` line in `main.py`, and a frontend slug-to-component map. Two alternatives were weighed: **per-box manifest files** scanned at startup (not taken — the list of boxes would no longer be readable in one place), and **keeping three explicit edits** (not taken — three places to forget, and it breaks the stated rule). The original objection to auto-discovery still holds for the *list of boxes*, which is why that stays hand-written; only the wiring from a known slug to its code is by convention. Revisit at roughly eight boxes, alongside question 13.

**8. Shared vs. isolated backends — one FastAPI app now; the Polyglot box forces the question.** _(2026-12-10)_ Every box lives in the single FastAPI app — one module per box under `backend/app/boxes/`, one Uvicorn process on port 8000, as recorded in the repo layout and dev topology in `TECH_STACK.md`. That is settled for Phase 0 and for every box that is Python. It cannot hold indefinitely: the **Polyglot box** in the candidate table reimplements a service in Go, Rust or TypeScript and therefore needs a second process. How the sidebar then reaches a non-Python box — proxied through FastAPI, a second Vite proxy target, or separate origins — is deferred to when that box is scoped, and is part of that box's lesson rather than a decision to take now.

**9. Testing policy — from the first box that persists data.** _(2026-12-10)_ No tests in Phase 0 or for the "Hello / Echo" box; the shell is small enough to verify by looking at it. Once a box stores data that can be silently corrupted, tests are part of "done" — and writing them is treated as that box's second lesson, not as overhead.

**10. Task granularity — whatever fits one sitting.** _(2026-12-10)_ No rule that a task must be a whole box or a single layer. See "Constraints" above.

**12. Deployment — eventually, as its own box.** _(2026-12-10)_ Hosting is a technology worth learning, so it is deferred to a future box rather than ruled out. Until then the architecture is not contorted to anticipate it — but choices that would make deployment unnecessarily painful are avoided, and the known consequences (static frontend on a separate origin from the API, CORS, environment-based configuration) are accepted as that box's content.

**13. Sidebar grouping — at roughly eight boxes.** _(2026-12-10)_ Recorded identically in the `TECH_STACK.md` decision log and in `STATUS.md`, so this is settled rather than open. Every box carries `domain`, `subdomain` and `status` from its first commit, which makes switching the sidebar from a flat list to domain groups a frontend-only change with no data migration. The trigger is ~8 boxes, or sooner if scanning the list becomes annoying — whichever comes first.

### Deliberately deferred

**6. What is the first real box after "Hello / Echo"?** Left open on purpose. The shell gets finished first; the choice is made once there is something to add a box *to*. The notes/CRUD box remains the obvious candidate, with the LLM playground the most thematically relevant alternative.

**11. Review ritual — what does "the author understood this change" mean?** Unresolved until there is real code to review; deciding the ritual before experiencing the problem would produce ceremony rather than a habit. The candidates on the table: the agent explains the change and the author must be able to interrogate it; a short "what I learned" write-up per box, in the author's own words; or simply running the app and reading every line of the diff. Settle this during the first box that needs real review.

### Still open

**5. API shape** — plain REST is assumed. Is there a box later that justifies trying GraphQL or gRPC for contrast?

**14. Does `craft` work as a domain, or is it a category error?** The other five classify *technologies*; `craft` classifies *how the project itself is built*, and its boxes may turn out to be write-ups rather than running code. Revisit once there is one real `craft` box — if it fits awkwardly in the sidebar, it may belong in `docs/` instead.
