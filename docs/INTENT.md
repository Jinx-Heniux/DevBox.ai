# Intent: DevBox.ai

> Status: Draft — living document. Update this file when the intent changes, not when the code changes (that's `STATUS.md`).
>
> Follows Anthropic's intent template — *Intent · Problem · Proposed outcome · Affected users and systems · Constraints · Open questions* — in that order, with two local changes: **Success criteria** is added before the questions, and **Open questions** is renamed **Questions and answers** because resolved questions stay in the document rather than being deleted.

## Intent

Build **DevBox.ai**, an **application marketplace**: a single-page web application with a left sidebar where applications are registered, browsed, searched and launched. It works like the marketplace in a cloud portal (Azure, AWS, Google Cloud) or the catalog of an online shop — providers list what they offer; users find it, read about it, and use it.

DevBox.ai is built with **Vue** (frontend) and **FastAPI** (backend), and **building it is how the author learns those two technologies.** Its features — catalog, search, forms, persistence, accounts — are each a natural next lesson in Vue or FastAPI.

The applications it lists are built **separately**, each one the vehicle for learning a different technology — React, TypeScript, Go, Java, Rust, and whatever comes next. An application is not part of DevBox.ai's code: it has its own codebase, its own process and its own stack. DevBox.ai holds only a *record* of it — what it is, what it is built with, who provides it, and where to launch it. Every new technology learned therefore produces something that lands in one durable, browsable place instead of a forgotten repo.

Two learning tracks, one home:

| Track | Technology | Vehicle |
|---|---|---|
| **The platform** | Vue + FastAPI | DevBox.ai itself |
| **The applications** | anything else | one app per technology, registered in DevBox.ai |

Equally important: the entire lifecycle — requirements, design, implementation, testing, review, documentation — is carried out through an **AI-native SDLC**, with an **AI agent** as the primary implementer and the human as the director, reviewer, and decision-maker. Learning *how to work this way* is a first-class goal, not a side effect.

**On terminology.** This document says "AI agent", not "AI coding agent" or "AI assistant". The agent works in two modes and both matter: **implementer** (acts on the repo — writes code, runs commands, edits docs) and **tutor/reviewer** (explains a concept, critiques a design, challenges a wrong answer). "Assistant" is too passive for the first; "coding agent" excludes the second. A specific tool is named only in `TECH_STACK.md`.

### The marketplace analogy

| Cloud portal / shop | DevBox.ai |
|---|---|
| Marketplace / product catalog | the app catalog |
| Product listing page | an app's detail page |
| Vendor / seller | **provider** — whoever registers and maintains an app |
| Customer | **user** — whoever browses and launches apps |
| Product categories | app categories |
| "Create" / "Buy" button | **Launch** — opens the app at its own URL |
| Seller dashboard | provider area — register, edit, retire apps (Phase 1) |

What the analogy deliberately does **not** carry over: payments, billing, ratings and reviews, quotas, provisioning. DevBox.ai never runs, hosts or deploys an app; it points to one that is already running.

Today the author is both provider and user. The two roles exist in the design from the start, so that real accounts (Phase 2) change *who may do what*, not the shape of the app.

## Problem

1. **Side projects scatter.** Learning a technology by building something works, but each project lands in its own repo and is forgotten within a month. Nothing accumulates, and there is nowhere to show the collection.
2. **Tutorials stay shallow.** A Vue or FastAPI tutorial teaches syntax, not how a real application fits together — routing, forms, search, persistence, auth, the frontend/backend contract. Those are learned by building something with real features.
3. **Integration is never practised.** Separate tutorials never meet. A platform that must describe, list and launch apps written in other stacks forces the boundary problems — URLs, metadata, contracts between independent systems — that are the hard and valuable part.
4. **No feedback loop.** Code written for a tutorial is never reviewed, refactored or maintained, so habits do not improve.
5. **AI-assisted work is unpractised.** Working effectively with AI agents — writing intent, scoping tasks, reviewing generated output, keeping an agent's context accurate — is a distinct skill with no safe, low-stakes venue to build it.

What is missing is a **durable home that is itself a real project**: building it teaches Vue and FastAPI, and every later project in another technology has somewhere to land.

## Proposed outcome

### Milestones

Each phase ships a working application and one coherent Vue/FastAPI lesson. Scope for the current phase lives in `SPEC.md`; progress in `STATUS.md`.

| Phase | What ships | Main lesson |
|---|---|---|
| **0 — Shell + read-only catalog** | Sidebar layout; Home, Browse and App detail pages; category filter and text search; a seeded catalog; Launch links. Hello / Echo as the first registered app | Components, routing, `fetch`, list rendering; path and query parameters, Pydantic response models |
| **1 — Registration** | SQLite; a provider area to register, edit and retire apps; validation on both sides | Forms, client + server validation, an ORM, CRUD endpoints, tests |
| **2 — Accounts and roles** | Sign-in; provider vs. user; providers manage only their own apps | Auth, route guards, Pinia for session state |
| **3 — The first foreign app** | An app built in another technology, registered and launched from DevBox.ai | The registration contract meets a stack the portal knows nothing about |

Phases are an order, not a schedule. After Phase 3, growth is driven by the apps: each new technology is a new app, and DevBox.ai grows only when an app needs something it lacks.

**Phase 0 is done when** a newcomer can clone the repo, follow the README, open DevBox.ai, browse or search the catalog, open Hello / Echo's detail page, click **Launch**, and use the app — a separate process — in a new tab.

### What an application is

Anything with a URL that the author built to learn something. DevBox.ai stores one record per app:

| Field | Meaning |
|---|---|
| `slug` | stable id, used in URLs |
| `name`, `summary`, `description` | what it is — a name, one line, a longer text |
| `category` | exactly one of the categories below |
| `tech` | tags for the stack it is built with, e.g. `react`, `typescript`, `go` |
| `provider` | who registered and maintains it |
| `launch_url` | where it runs; **Launch** opens this |
| `repo_url` | its source code — optional |
| `status` | `planned`, `building` or `live`, so the catalog shows the roadmap, not only what is finished |

**The record is the whole contract.** DevBox.ai never imports an app's code; an app never depends on DevBox.ai to run.

### Categories and tech tags

Two ways to find an app, answering two different questions:

- **Category — "what does it do?"** Exactly one per app, from a short list owned by DevBox.ai.
- **Tech tags — "what is it built with?"** Any number per app. Since every app exists to teach a technology, "show me everything I built in Rust" is a first-class query.

| ID | Category |
|---|---|
| `dev-tools` | Developer Tools |
| `productivity` | Productivity |
| `ai-data` | AI & Data |
| `games` | Games & Fun |
| `demos` | Demos & Samples |

**Rules:** classify by what an app *does*, never by what it is built with — that is what tags are for. Tags are lowercase common names (`fastapi`, not `FastAPI`). An empty category is fine. Recategorising an app is a one-field edit; the list itself is revisable.

### Candidate applications

Not committed; each is a reason to learn a stack.

| App | Stack to learn | Category |
|---|---|---|
| Hello / Echo | FastAPI + plain HTML — the sample, ships in Phase 0 | `demos` |
| Markdown notes | React + TypeScript | `productivity` |
| URL shortener | Go | `dev-tools` |
| Snippet manager | Java + Spring Boot | `dev-tools` |
| Image resizer | Rust | `dev-tools` |
| Chart dashboard | Svelte, or React + a charting library | `ai-data` |
| LLM playground | any — streaming and a model API | `ai-data` |
| A small game | TypeScript + Canvas | `games` |

### The SPA and its sidebar

The sidebar is the portal's navigation, as in a cloud console — not a list of apps:

```text
DevBox.ai
──────────────────
Home
Browse apps
Categories
  Developer Tools
  Productivity
  AI & Data
  Games & Fun
  Demos & Samples
──────────────────
Provider            ← Phase 1
  My apps
  Register an app
```

The main area shows the selected page. The URL always reflects what is on screen (`/apps`, `/apps?category=demos`, `/apps/hello-echo`), so links are shareable and reload-safe. **Launch** opens the app in a new browser tab at its own URL; DevBox.ai stays where it was.

### Process outcome

A worked, documented example of an AI-native SDLC on a real (if small) codebase:

- Intent written before code (this document).
- Work scoped into tasks an agent can complete and a human can review in one sitting.
- `AGENTS.md` as the agent's standing instructions; `docs/STATUS.md` as the shared memory of what is built; `docs/PROMPT_LOG.md` as the record of how.
- Human review of every change — *merged without being understood* counts as a failure.

## Affected users and systems

**Users**

- **Primary — the author**, in three roles: *learner* (building the portal in Vue and FastAPI), *provider* (registering apps built in other stacks), *user* (browsing and launching them). Judged by "Success criteria" below.
- **Modelled roles — provider and user.** In the design from Phase 0, simulated until Phase 2: no sign-in, the provider area visible to everyone, `provider` a plain text field.
- **Secondary — future readers.** Anyone browsing the public repo for a worked example of an AI-native SDLC or a Vue + FastAPI application. They should understand the project from `docs/` alone.
- **Non-users.** No external providers, customers or production traffic.

**Systems**

- **Portal frontend** — Vue SPA, built and served as static assets in production.
- **Portal backend** — FastAPI (Python), serving the catalog API.
- **Persistence** — a seeded in-code catalog in Phase 0; SQLite from Phase 1.
- **Registered applications** — independent processes in any stack, reached only through their `launch_url`. Locally, each runs on its own `localhost` port. The Hello / Echo sample lives in this repo under `apps/hello-echo/`.
- **Version control / CI** — GitHub; CI added once there is something worth gating.
- **AI agent** — operates on the repo under `AGENTS.md`, a tool-agnostic convention. The specific tool is recorded in `TECH_STACK.md`, so swapping it is a stack decision, not an intent change.
- **Local dev environment** — WSL2 on Windows; Linux-compatible tooling and paths.
- **Hosting** — out of scope for now; see question 12.

## Constraints

**Hard**

- **The portal is Vue + FastAPI.** Fixed — learning these two is why the portal exists.
- **Registered apps may use any stack.** That is their purpose; the portal assumes nothing about an app's language or framework.
- The left-sidebar SPA layout is the portal's defining shape.
- **The portal and its apps are decoupled.** The app record is the only contract. Stopping or deregistering an app never breaks the portal; an app never imports portal code; the portal never builds, runs or hosts an app.
- Must run locally on WSL2 with no paid services.

**Soft / guiding**

- **Start small, stay small.** Each phase ships the smallest thing that works end to end. No database before Phase 1, no auth or state library before Phase 2, no Docker until something needs it.
- **Comprehensibility over cleverness.** If the author cannot explain a piece of code, it does not stay — even if it works.
- **One new idea at a time.** In the portal, a step introduces one main Vue or FastAPI idea; in an app, the technology *is* the idea.
- **The marketplace is a learning vehicle, not a product.** Features of real marketplaces (ratings, billing, recommendations) are built only if they teach something the author wants to learn.
- **Depth is chosen per app, before it starts** — a quick taste or a deep dig, written down in the app's notes, so "finished" means something specific.
- **A task is whatever fits one sitting.** If a diff is too big to understand, split the *next* one rather than waving it through.
- **Documentation is part of done.** `STATUS.md` updated when work completes; `TECH_STACK.md` when a dependency enters or leaves.
- **Agent-friendly repo.** Conventional structure, explicit naming, instructions in `AGENTS.md`.
- **Solo pace.** No deadlines. Progress is measured in features and apps understood.

## Success criteria

Four things, in the order that matters.

1. **A portal and a shelf of apps the author can still explain.** The workings of DevBox.ai and the core of each registered app could be sketched on a whiteboard months later, from memory. Retained understanding of Vue, FastAPI and each app's technology is the real output; the software is the by-product.
2. **Fluency at directing an agent.** A repeatable personal method for the AI-native SDLC: writing intent, sizing a task, reviewing generated code, keeping an agent's context accurate.
3. **It is still alive.** A newly registered app months from now — because giving the next project a home stayed cheap.
4. **It is worth showing someone.** A public repo a stranger could learn from: current docs, clear code, a visible worked example of AI-assisted engineering — and a catalog that shows the technologies learned.

**Explicit non-goals.** Velocity, line count, app count for its own sake, feature parity with real marketplaces, production readiness. An app abandoned once its lesson was learned is a success; it stays in the catalog with its status.

## Questions and answers

Resolve as they become blocking; record the answers here. Numbering is stable — a resolved question keeps its number and stays visible.

On 2026-12-12 the intent changed from a collection of in-repo learning "boxes" to an application marketplace (`PROMPT_LOG.md` #014). Answers that no longer apply are marked **Superseded**, not deleted.

### Resolved

**1. Frontend language — JavaScript.** _(2026-12-10)_ Plain JS, not TypeScript, for the portal. Fewer moving parts and a faster route to a working screen; Vue's documentation assumes it. _Since 2026-12-12 this covers the portal only_ — a registered app may well use TypeScript as its lesson. Migrating the portal to TS later remains an option, and a better lesson for having a before-and-after.

**2. UI styling — hand-written CSS.** _(2026-12-10)_ Scoped CSS in single-file components, with CSS custom properties for design tokens. Building the layout by hand teaches what a utility framework or component library would hide. A library is reconsidered only when a feature needs complex widgets — and adopting it is then the lesson.

**3. State management — Pinia from Phase 2.** _(2026-12-10, revised 2026-12-12)_ Component state plus props and events is enough for a read-only catalog and for forms. Pinia arrives with the first state that must survive navigation between pages: the signed-in session in Phase 2.

**4. Python environment manager — `uv`.** _(2026-12-10)_ One tool for Python versions, environments and packages; `pyproject.toml`-based; lockfiles by default. The portal backend and the Hello / Echo sample are separate `uv` projects. Must be installed before backend scaffolding.

**9. Testing policy — from the first feature that persists data.** _(2026-12-10, re-anchored 2026-12-12)_ No tests in Phase 0. From Phase 1 (registration and SQLite) tests are part of "done" — stored data can be silently corrupted in a way a rendered page cannot.

**10. Task granularity — whatever fits one sitting.** _(2026-12-10)_ See "Constraints".

**12. Deployment — eventually, as its own milestone.** _(2026-12-10)_ Deferred, not ruled out. Launch links make it concrete: an app is launchable only where its URL is reachable, so locally that means `localhost` ports. Known consequences of real hosting — separate origins, CORS for the portal API, environment config, SPA fallback — are accepted as that milestone's content.

**15. Who are providers and users — the author, in both roles, simulated.** _(2026-12-12)_ No sign-in until Phase 2. The provider area is visible to everyone and `provider` is a text field. Real multi-user accounts are Phase 2's lesson.

**16. What "use an app" means — a launch link.** _(2026-12-12)_ **Launch** opens `launch_url` in a new tab. Embedding an app in an iframe beside the sidebar is _deferred_, possibly as a per-app opt-in. Reverse-proxying apps under `/apps/<slug>` is _declined_: it would put the portal in the path of every app's traffic and break the decoupling constraint.

**17. Taxonomy — categories plus tech tags.** _(2026-12-12)_ A short category list for "what does it do?", free-form tags for "what is it built with?". Replaces the six learning domains. See "Categories and tech tags".

**18. Hello / Echo — kept, as the first registered app.** _(2026-12-12)_ A minimal FastAPI app serving one HTML page and `POST /api/echo`, living in `apps/hello-echo/` and running as its own process. Deliberately separate from the portal backend, so Phase 0 already proves the launch path and the decoupling.

**19. The AI-native SDLC stays a first-class goal.** _(2026-12-12)_ It was not mentioned in the re-founded intent, and was kept on purpose. `AGENTS.md`, `PROMPT_LOG.md` and success criterion 2 depend on it.

### Superseded (2026-12-12)

**6. What is the first real box after Hello / Echo?** Replaced by the milestones. The first app in another technology is Phase 3; which stack it uses is question 20.

**7. Box registration — the catalog drives everything.** Apps are registered as *data*, not code: a seed list in Phase 0, API and forms in Phase 1. No slug-convention mounting of code is needed, because the portal no longer contains app code.

**8. Shared vs. isolated backends.** Answered by the new intent: every app is its own process by definition. The portal backend serves only the portal.

**13. Sidebar grouping at roughly eight boxes.** The sidebar is now portal navigation; categories appear in it from Phase 0.

**14. Does `craft` work as a domain?** Domains are gone. The AI-native SDLC lives in `docs/` and in question 19, not in the catalog.

### Deliberately deferred

**11. Review ritual — what does "the author understood this change" mean?** Settle during the first change that needs real review. Candidates: the agent explains and the author interrogates; a short "what I learned" note per phase or app; reading every line of the diff.

**20. Which technology does the first foreign app use?** Chosen when Phase 2 is done. The candidate table is a starting point.

### Still open

**5. API shape** — plain REST for the portal. GraphQL or gRPC for contrast may fit better as the lesson of an *app* than as a change to the portal.

**21. Where does an app's code live?** Each in its own repo, or under `apps/` in this one? Hello / Echo sits in `apps/` as a sample. Separate repos keep the decoupling honest but risk the scattering of problem 1; one repo keeps everything together but blurs the boundary.

**22. How does an app describe itself?** Typed into the portal's form (the Phase 1 default), or a manifest file in the app's own repo (e.g. `devbox.json`) that the portal imports?

**23. Should the portal check that an app is reachable before showing Launch?** Useful once apps run on their own ports and are often stopped; costs a background check and a new status.
