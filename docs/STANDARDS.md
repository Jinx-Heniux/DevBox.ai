# Coding Standards

> How code is written in this repository. It sits alongside [`SPEC.md`](./SPEC.md) (what to build), [`SECURITY.md`](./SECURITY.md) (rules that protect users), [`TECH_STACK.md`](./TECH_STACK.md) (tools and quality gates) and [`REVIEW.md`](./REVIEW.md) (how changes are checked). If this file disagrees with any of them, they win; report the disagreement.
>
> Formatting is not argued about here. The tools in `TECH_STACK.md` §7 (ruff, mypy strict, eslint, prettier, stylelint, vue-tsc) settle it, and CI enforces it. This file covers what the tools can't check.

---

## 1. What good code looks like here

Good code in DevBox.ai is:

- **Correct first.** It does what the requirement says, including when the input is hostile or something fails.
- **Easy to read.** Someone new can follow it top to bottom without a guide. Each name says what the thing is or does.
- **Small and focused.** Each function, module and component has one job you can describe in a sentence.
- **Traceable.** You can find which requirement (FR-n, SEC-n, UX-n, …) a piece of code exists for.
- **Safe by default.** The easy way to use it is the secure way.
- **Tested by its behaviour.** Its tests describe what it does, not how it does it.

## 2. General guidelines

### Naming

- Choose names carefully so the code is expressive. A good name makes a comment unnecessary.
- Name things after the domain: `published_apps`, `viewer`, `listing`, not `data`, `items`, `obj`, `tmp`, `info`.
- Booleans read as statements: `is_admin`, `has_demo`, `canPublish`.
- Functions are verbs that say what they return or do: `search_published_apps`, `formatDate`. A function called `get_…` doesn't write anything.
- Use the same word for the same concept everywhere: the term used in `SPEC.md` (app, release, instance, provider, viewer) is the term in code, API and UI.
- Avoid abbreviations except widely known ones (`id`, `url`, `db`). Constants are `UPPER_SNAKE_CASE` and give magic numbers a name (`MAX_PAGE_SIZE`, not `100`).

### Functions and modules

- Prefer short functions with one purpose. If you need "and" to describe a function, split it. Cyclomatic complexity is capped at 10 per function (ESLint `complexity`, ruff `C901`).
- Return early instead of nesting conditions.
- Keep side effects visible: a function that writes to the database, calls the network or logs should look like it does.
- Pass dependencies in (session, viewer, clock, settings) rather than reaching for globals. This keeps code testable without patching.
- Keep functions pure where possible; isolate input and output at the edges.

### Abstraction

- Keep a clean separation of concerns, with the layers in §3.
- **Don't abstract before you need it.** Write the concrete thing first. Extract a shared helper or base class when there is a second real use and the shape is clear, not in anticipation. Three similar lines are better than the wrong abstraction.
- Don't build options, flags, plugins or configuration nobody has asked for. That is also "nothing outside the spec" (`AGENTS.md`).

### Comments and docstrings

- Write code clear enough that only short comments are needed. Comments mostly explain **why**: a constraint, a requirement, a non-obvious decision, a workaround and its cause.
- Do not comment what the next line plainly does.
- Cite the requirement when it is the reason: `# SEC-8: owned tables are only queried here.`
- Each module starts with a docstring (Python) or header comment (where useful in TypeScript/Vue) saying what it is for and which requirements it serves.
- Public functions get a one-line docstring when the name alone doesn't say everything.
- A comment that disagrees with the code is a bug. Update or remove it in the same change.

### Dead code and leftovers

- **Don't comment out code; delete it.** Git remembers it.
- No unused imports, variables, parameters, functions, files or dependencies.
- No `print`, `console.log` or debugger statements in committed code. Use the structured logger.
- No `TODO` without an owner or a link to where it is tracked (a change folder, `docs/specs/open-items.md` §16 or an issue). Prefer to finish the work or record it in `Open threads` of the prompt log.

### Errors

- Fail loudly and early. Don't swallow exceptions, and don't catch a broad `Exception`/`unknown` unless you rethrow, translate it at a boundary or log it with context.
- Validate untrusted input at the boundary (Pydantic models on the backend), then trust the types inside.
- Errors shown to users say what failed and what they can do (UX rules in `docs/specs/ux.md`). Errors never leak stack traces, SQL, secrets or other users' data.

## 3. Backend (Python, FastAPI, SQLAlchemy)

- **Layers, in one direction:** `routers/` → `services/` → `db/`. `schemas/` holds the Pydantic request and response models.
  - Routers parse input, call a service and return a schema. They hold no business logic and never query owned tables (SEC-8).
  - Services hold the business rules and **every query on owned data**, scoped by owner or viewer in the query itself.
  - `db/models.py` describes tables; it doesn't hold business logic.
- **Typed everywhere.** mypy runs in strict mode. Don't use `Any` where a real type is possible, and don't add `# type: ignore` or `# noqa` without a reason on the same line.
- **Async all the way.** Don't call blocking I/O from an async path.
- **Schema changes are Alembic migrations**, reversible, and pass the upgrade → downgrade → upgrade round trip.
- **Every audited write** (SEC-10) records its audit event in the same transaction as the write.
- **Logging** goes through `app.logging`, structured, never with secrets, tokens or personal data beyond what `PRIV-1` allows.
- Prefer immutable value objects (`@dataclass(frozen=True)`, Pydantic models) for data passed between layers.
- Configuration comes from `app.config` (environment, documented in `.env.example`), never hard-coded.

## 4. Frontend (Vue 3, TypeScript, Vite)

- **Composition API with `<script setup lang="ts">`**, strict TypeScript. Type props and emits with `defineProps<…>()` / `defineEmits<…>()`. Avoid `any`; use `unknown` and narrow it.
- **Pages** (`pages/`) compose; **components** (`components/`) are small and reusable; **logic** that isn't about rendering lives in `lib/` (plain functions and composables such as `useAsync`) so it can be unit-tested without mounting.
- **API calls go through the generated client** (`api/client.ts`). Never hand-write request or response types that the OpenAPI schema already defines.
- **Never render HTML strings** (`v-html`, `innerHTML`) — SEC-7. Markdown goes through the existing allowlisted renderer.
- **Styling uses tokens.** Colours, spacing and type come from `styles/tokens.css`; no raw hex values elsewhere. Follow the `brand` skill for visual decisions.
- **Accessibility is part of done:** semantic elements first (`button`, `a`, headings in order), labels for every control, visible focus, and loading, empty and error states for every data view (UX-3). axe must pass in both themes.
- External links follow UX-11 (`rel="noopener noreferrer"` with `target="_blank"`).

## 5. Tests

- **Every change ships with tests**, and every endpoint on owned data has a cross-tenant test (`SECURITY.md` §6).
- **Test behaviour, not implementation.** Assert on what a caller or user can observe: API responses, rendered text and roles, database state. Avoid brittle tests tied to private functions, internal call order, CSS classes or exact markup.
- **Query the UI the way a user would:** by role, label and visible text. Use `data-testid` only when nothing user-facing identifies the element.
- **One reason to fail per test.** Name the test after the behaviour it checks: `test_draft_app_is_hidden_from_other_providers`, not `test_get_app_2`.
- **Use real dependencies where practical.** Backend tests run against real Postgres; mock only what is outside our control (third-party HTTP, time) and do it at the edge.
- **Build test data with the factories** (`tests/factories.py`, `e2e/fixtures.ts`) and only set the fields the test cares about.
- **Tests are deterministic.** No sleeps to wait for things, no dependence on test order, the wall clock or the network.
- **Never skip, weaken or delete a test to make CI pass**, and never commit `.only`.
- Test fixtures never contain real secrets or personal data.

## 6. Not acceptable

Review flags every one of these, however small the change. Most also break a rule in `AGENTS.md` or `SECURITY.md`, which makes them Important under `REVIEW.md` and blocks the merge:

- Secrets, tokens, keys or credentials anywhere in the repository, logs or PR text.
- A query on owned data outside `services/`, or without owner scoping.
- Authorisation done only on the frontend.
- HTML strings rendered into the DOM.
- Building SQL, shell commands or tsquery syntax from user input by string concatenation.
- Behaviour, endpoints, stored data, controls or dependencies that the spec (`SPEC.md` and its spec files in `docs/specs/`) and the active change don't describe.
- Commented-out code, dead code, debug prints.
- Silenced checks (`# type: ignore`, `# noqa`, `eslint-disable`, `any`) without a reason next to them.
- Manual database edits instead of migrations.
- Skipped, weakened or deleted tests; tests that pass without asserting anything meaningful.
- Copy-pasted logic that should already be shared, and speculative abstraction that isn't shared by anything yet.

## 7. Before you call it done

- [ ] It does what the cited requirements say, and nothing more.
- [ ] Names read well; functions are short and focused; comments explain why.
- [ ] No dead code, debug output or unexplained suppressions.
- [ ] Tests cover the behaviour, including failure and cross-tenant cases where relevant.
- [ ] `make check` passes (every quality gate in `TECH_STACK.md` §7, including complexity ≤ 10 per function and the coverage floors).
- [ ] `SPEC.md`, the affected spec files in `docs/specs/`, `SECURITY.md` and `TECH_STACK.md` are updated in the same change if it affects them.
