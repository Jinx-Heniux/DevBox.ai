# Intent: DevBox.ai

> Status: Draft — living document. Update this file when the intent changes, not when the code changes (that's `STATUS.md`).

## Intent

Build **DevBox.ai**, a personal learning platform: a single-page web application with a left sidebar that hosts a growing collection of small, self-contained sub-projects ("boxes"). Each box is an excuse to learn one concrete piece of computer technology — a frontend pattern, a backend technique, a language, a framework, a protocol, a deployment model.

The application itself is the first lesson. Every later box is added to a shell that already exists, so the cost of starting the *next* experiment stays near zero.

Equally important: the entire lifecycle — requirements, design, implementation, testing, review, documentation — is carried out through an **AI-native SDLC**, with an AI coding agent (Claude Code) as the primary implementer and the human as the director, reviewer, and decision-maker. Learning *how to work this way* is a first-class goal, not a side effect.

## Problem

Learning software engineering by reading tutorials produces knowledge that evaporates. Typical failure modes:

1. **Tutorial sprawl.** Each new technology means a new throwaway repo, new boilerplate, new setup. Most of the effort goes into scaffolding, not into the thing being learned, and nothing accumulates.
2. **No shared context.** A React tutorial, a FastAPI tutorial, and a Postgres tutorial never meet. The integration — the part that is actually hard and actually valuable — is never practiced.
3. **No feedback loop.** Code written for a tutorial is never reviewed, never refactored, never maintained. Mistakes are not surfaced, so habits do not improve.
4. **AI-assisted development is unpracticed.** Working effectively with coding agents is a distinct skill — writing intent, scoping tasks, reviewing generated code, keeping an agent's context accurate. There is no safe, low-stakes venue to build that skill deliberately.

What is missing is a **single durable home** where each new technology is added as a module next to everything learned before, and where the act of building is itself a rehearsal of AI-assisted engineering.

## Proposed outcome

### Phase 0 — the shell (first deliverable)

A small, working, end-to-end application:

- **Frontend**: a Vue SPA with a persistent left sidebar listing available sub-projects, and a main content area that renders the selected one. Client-side routing; the URL reflects the selected box so links are shareable and reload-safe.
- **Backend**: a FastAPI service exposing a JSON API, with auto-generated OpenAPI docs at `/docs`.
- **Integration**: the sidebar's contents are served by the backend (e.g. `GET /api/projects`), so adding a box is a data change rather than a frontend rewrite. One trivial end-to-end box ships with it — for example a "Hello / Echo" box that posts input to the backend and renders the response — proving the full request path works.
- **Repo hygiene**: one repository, clear `frontend/` and `backend/` separation, a documented one-command local startup for each, and `docs/` kept current.

Phase 0 is done when a newcomer can clone the repo, follow the README, see the sidebar in a browser, click a box, and watch a real response come back from FastAPI.

### Ongoing — the boxes

After the shell exists, each learning topic becomes a new box. Candidates (ordered loosely by increasing difficulty, not committed to):

| Box | What it teaches |
|---|---|
| Markdown notes | CRUD, persistence, forms, validation |
| Snippet manager | Database modelling, search, pagination |
| Live chat / ticker | WebSockets, streaming, async Python |
| Auth playground | Sessions vs. JWT, password hashing, route guards |
| Chart dashboard | Data visualisation, aggregation endpoints |
| File upload | Multipart handling, storage, background jobs |
| LLM playground | Calling a model API, streaming responses, prompt design |
| Polyglot box | The same small service reimplemented in a second language (e.g. Go, Rust, TypeScript) for comparison |

### Process outcome

A worked, documented example of an AI-native SDLC on a real (if small) codebase:

- Intent written before code (this document).
- Work scoped into tasks an agent can complete and a human can review in one sitting.
- `AGENTS.md` maintained as the agent's standing instructions; `docs/STATUS.md` maintained as the shared memory of what is actually built.
- Human review of every change — the goal is understanding, so *merged without being understood* counts as a failure.

## Affected users and systems

**Users**

- **Primary — the author (solo learner).** Writes intent, directs the agent, reviews and runs the code, decides what to learn next. Success = understanding gained, not lines shipped.
- **Secondary — future readers.** Anyone browsing the public repo for a worked example of an AI-native SDLC or a Vue + FastAPI starter. They should be able to understand the project from `docs/` alone.
- **Non-users.** No external end users, no customers, no production traffic. Nothing here needs to survive contact with the public internet.

**Systems**

- **Frontend app** — Vue SPA, built and served as static assets in production.
- **Backend service** — FastAPI (Python), serving the JSON API.
- **Persistence** — none in Phase 0. Introduced (SQLite first) by whichever box needs it first.
- **Version control / CI** — GitHub; CI added once there is something worth gating.
- **AI coding agent** — Claude Code, operating on the repo under the instructions in `AGENTS.md`.
- **Local dev environment** — WSL2 on Windows; Linux-compatible tooling and paths.
- **Hosting** — out of scope for Phase 0; revisited once there is something worth deploying.

## Constraints

**Hard**

- Frontend is **Vue**; backend is **FastAPI**. These are fixed for the shell so that learning effort goes into the boxes, not into re-litigating the foundation.
- The sidebar + content SPA layout is the app's defining shape. New boxes plug into it; they don't replace it.
- Each box must be **self-contained and removable** — deleting one must not break the shell or any other box.
- Must run locally on WSL2 with no paid services required.

**Soft / guiding**

- **Start small, stay small.** Phase 0 ships the smallest thing that genuinely works end to end. No state management library, no database, no auth, no Docker until a box actually needs it.
- **Comprehensibility over cleverness.** If the author cannot explain a piece of code, it does not stay — even if it works.
- **One concept at a time.** A box should introduce one primary new idea, not five.
- **Documentation is part of done.** `docs/STATUS.md` is updated when work completes; `docs/TECH_STACK.md` is updated when a dependency enters or leaves.
- **Agent-friendly repo.** Conventional structure, explicit naming, instructions in `AGENTS.md`, so an agent arriving with no prior context can orient itself quickly.
- **Solo pace.** No deadlines. Progress is measured in boxes completed and understood.

## Open questions

Resolve as they become blocking; record the answers here rather than in chat history.

**Frontend**

1. **Build tooling and language** — Vite is the default assumption. TypeScript or plain JavaScript? (TS costs more friction up front and teaches more; JS is faster to start.)
2. **UI styling** — hand-written CSS, a utility framework (Tailwind), or a component library (PrimeVue, Vuetify, Naive UI)? Writing CSS by hand teaches more; a library ships faster and looks better sooner.
3. **State management** — assume none for Phase 0. At what point does Pinia become justified?

**Backend**

4. **Python environment manager** — `uv`, Poetry, or stdlib `venv` + `pip`?
5. **API shape** — plain REST is assumed. Is there a box later that justifies trying GraphQL or gRPC for contrast?

**Boxes and content**

6. **What is the first real box after "Hello / Echo"?** The notes/CRUD box is the obvious candidate but is not yet committed to.
7. **How is a box registered?** Hard-coded list in the backend to start, or a manifest/plugin convention from day one? (Favouring hard-coded; revisit at ~5 boxes.)
8. **Shared vs. isolated backends** — does every box live in the one FastAPI app, or will some boxes eventually run as separate services behind the same sidebar?

**Process**

9. **Testing policy** — when do tests become mandatory? (Proposal: no tests in Phase 0; from the first box with persistence onward, tests are part of done.)
10. **Task granularity for the agent** — what is the right size of a unit of work: one box per task, or one layer (API, then UI) per task?
11. **Review ritual** — what does "the author understood this change" concretely mean, and how is it recorded?
12. **Deployment** — if and when the app is hosted, where, and does that change the architecture (e.g. static frontend + separate API origin, CORS, environment config)?
