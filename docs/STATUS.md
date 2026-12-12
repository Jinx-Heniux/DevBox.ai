# Status

_Last updated: 2026-12-12_

## Current phase

**Phase 0 — shell + read-only catalog.** Planning restarted on 2026-12-12, when the intent changed from in-repo learning "boxes" to an application marketplace (`PROMPT_LOG.md` #014). No code written yet.

## Milestones

| Phase | Scope | State |
|---|---|---|
| 0 | Shell + read-only catalog; Hello / Echo launchable | Planning |
| 1 | Registration — SQLite, provider forms, tests | Not started |
| 2 | Accounts and roles — sign-in, provider vs. user, Pinia | Not started |
| 3 | First app built in another technology | Not started |

## Done

- [x] Repo initialised, `AGENTS.md` written — update triggers for all docs plus the prompt-logging rules
- [x] `docs/PROMPT_LOG.md` — verbatim log of every prompt, one entry per task, with turn-level context
- [x] Intent re-founded as an app marketplace — `INTENT.md`, `TECH_STACK.md` and `STATUS.md` rewritten; questions 15–19 resolved (roles, launch, taxonomy, Hello / Echo, AI-native SDLC kept); 6, 7, 8, 13, 14 superseded
- [x] Carried over from the box design and still valid: Vue 3 + Vite + JavaScript, Vue Router (history mode), plain CSS + brand tokens and fonts, FastAPI + Pydantic v2 + Uvicorn, `uv`, Ruff / ESLint / Prettier, testing trigger, version policy

_History:_ entries #001–#013 in `PROMPT_LOG.md` built the earlier box design — intent, stack, requirements interview, domain taxonomy, `SPEC.md` and its cross-check.

## Superseded

- `docs/SPEC.md` — specified Phase 0 of the box design. Marked superseded; to be rewritten for the marketplace before scaffolding. Its visual-design section (§5) mostly carries over.

## Decisions that unblock scaffolding

- **Portal = Vue + FastAPI; apps = any stack.** The app record is the only contract
- **Apps are data, not code** — Phase 0 catalog is seeded in `backend/app/catalog.py`
- **Launch = new tab to `launch_url`**; no iframe, no proxy
- **Categories + tech tags** — five categories, free-form lowercase tags
- **Hello / Echo is a separate process** in `apps/hello-echo/`, port 8001
- **Frontend language: JavaScript**; **styling: hand-written CSS**; **lint + format from scaffold time**
- **Python env: `uv`** — **must be installed on the dev machine first**
- **Tests: none in Phase 0** — mandatory from Phase 1

## Next up

- [ ] Rewrite `docs/SPEC.md` for the marketplace Phase 0
- [ ] Install `uv` on the dev machine
- [ ] Scaffold `frontend/` — Vue 3 + Vite, JavaScript, ESLint + Prettier
- [ ] Scaffold `backend/` — FastAPI + Uvicorn via `uv`, with `GET /api/health`
- [ ] `backend/app/catalog.py` — `CATEGORIES` + `APPS` seed; `GET /api/categories`, `GET /api/apps` (search + filters), `GET /api/apps/{slug}`
- [ ] Sidebar layout + Vue Router — Home, Browse, App detail, Not found
- [ ] `apps/hello-echo/` — sample app on port 8001, seeded in the catalog with its `launch_url`
- [ ] `README.md` — one-command startup for the portal frontend, portal backend and Hello / Echo

## Not started

Phases 1–3. See "Explicitly out of scope for now" in `docs/TECH_STACK.md`.
