# Status

_Last updated: 2026-12-10_

## Current phase

**Phase 0 — the shell.** Planning stage. No code written yet.

## Done

- [x] Repo initialised, `AGENTS.md` written
- [x] `docs/INTENT.md` — intent, problem, proposed outcome, affected users and systems, constraints, success criteria, questions and answers
- [x] `docs/TECH_STACK.md` — stack decisions, repo layout, Phase 0 API contract, decision log
- [x] `docs/PROMPT_LOG.md` — verbatim log of every prompt, organised one entry per task (not per message); `AGENTS.md` now requires updating it on every prompt
- [x] `AGENTS.md` — update triggers for all four docs, plus the prompt-logging rules
- [x] Requirements interview — success criteria added to `INTENT.md`; open questions #1, #2, #4, #9, #10, #12 resolved; #6 and #11 deliberately deferred

## Decisions that unblock scaffolding

- **Frontend language: JavaScript** (not TypeScript) — a TS migration becomes its own box later
- **Python env: `uv`** (not `venv` + `pip`) — **must be installed on the dev machine first**
- **Styling: hand-written scoped CSS** + custom properties; no Tailwind, no component library
- **Tests: none yet** — mandatory from the first box that persists data

## Next up

- [ ] Install `uv` on the dev machine
- [ ] Scaffold `frontend/` — Vue 3 + Vite, JavaScript, ESLint + Prettier
- [ ] Scaffold `backend/` — FastAPI + Uvicorn via `uv`, with `GET /api/health`
- [ ] Sidebar layout + Vue Router, driven by `GET /api/projects`
- [ ] "Hello / Echo" box — first end-to-end round trip
- [ ] `README.md` with one-command startup for each side

## Not started

Everything else. See "Explicitly out of scope for now" in `docs/TECH_STACK.md`.
