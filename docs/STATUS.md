# Status

_Last updated: 2026-12-11_

## Current phase

**Phase 0 — the shell.** Planning stage. No code written yet.

## Done

- [x] Repo initialised, `AGENTS.md` written
- [x] `docs/INTENT.md` — intent, problem, proposed outcome, affected users and systems, constraints, success criteria, questions and answers
- [x] `docs/TECH_STACK.md` — stack decisions, repo layout, Phase 0 API contract, decision log
- [x] `docs/PROMPT_LOG.md` — verbatim log of every prompt, organised one entry per task (not per message); `AGENTS.md` now requires updating it on every prompt
- [x] `AGENTS.md` — update triggers for all four docs, plus the prompt-logging rules
- [x] Requirements interview — success criteria added to `INTENT.md`; open questions #1, #2, #4, #9, #10, #12 resolved; #6 and #11 deliberately deferred
- [x] Domain taxonomy — six domains, classification rules, and the sidebar/folder structure written into `INTENT.md`; Phase 0 API contract in `TECH_STACK.md` brought into line; questions #13 and #14 opened
- [x] Questions #3, #7, #8 and #13 resolved from facts already recorded in `TECH_STACK.md` and `STATUS.md` — no new decisions, just writing down what the other docs already implied. `### Still open` now holds only #5 (API shape) and #14 (is `craft` a domain?)
- [x] `docs/SPEC.md` — MVP (Phase 0) requirements, acceptance list, backend and frontend design, visual design from the `brand` skill. Reviewed by the author: endpoint renamed to `GET /api/boxes`, darker Cerulean/Raspberry fills accepted, only Hello / Echo seeded, font and dark-mode choices accepted. Question 7 (box registration) revised: the catalog drives everything, so adding a box needs one shared edit instead of three
- [x] `SPEC.md` cross-checked against `TECH_STACK.md` — Vite, Vue Router, Uvicorn and Pydantic v2 now _Decided_; lint/format tools set up at scaffold time; box modules moved to `backend/app/boxes/`; error contract, version policy and lockfiles recorded

## Decisions that unblock scaffolding

- **Frontend language: JavaScript** (not TypeScript) — a TS migration becomes its own box later
- **Python env: `uv`** (not `venv` + `pip`) — **must be installed on the dev machine first**
- **Styling: hand-written scoped CSS** + custom properties; no Tailwind, no component library
- **Tests: none yet** — mandatory from the first box that persists data
- **Lint + format from the start** — Ruff, ESLint and Prettier are set up when each side is scaffolded
- **Six domains, flat sidebar** — every box carries `domain`, `subdomain` and `status` from the first commit, but the sidebar stays a flat list until ~8 boxes exist
- **Box folders are flat and slug-keyed** — registration lives in `backend/app/catalog.py`, not in the directory structure; box modules (`backend/app/boxes/`) and components (`frontend/src/boxes/`) are found from the slug by convention, kept apart from shell code

## Next up

- [ ] Install `uv` on the dev machine
- [ ] Scaffold `frontend/` — Vue 3 + Vite, JavaScript, ESLint + Prettier
- [ ] Scaffold `backend/` — FastAPI + Uvicorn via `uv`, with `GET /api/health`
- [ ] `backend/app/catalog.py` — DOMAINS + BOXES registries, served by `GET /api/domains` and `GET /api/boxes`
- [ ] Sidebar layout + Vue Router — flat list for now, driven by `GET /api/boxes`
- [ ] "Hello / Echo" box — first end-to-end round trip
- [ ] `README.md` with one-command startup for each side

## Not started

Everything else. See "Explicitly out of scope for now" in `docs/TECH_STACK.md`.
