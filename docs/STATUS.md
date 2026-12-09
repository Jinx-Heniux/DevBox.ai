# Status

_Last updated: 2026-12-09_

## Current phase

**Phase 0 — the shell.** Planning stage. No code written yet.

## Done

- [x] Repo initialised, `AGENTS.md` written
- [x] `docs/intent.md` — intent, problem, proposed outcome, affected users and systems, constraints, open questions
- [x] `docs/TECH_STACK.md` — stack decisions, repo layout, Phase 0 API contract, decision log
- [x] `docs/PROMPT_LOG.md` — verbatim log of every prompt, organised one entry per task (not per message); `AGENTS.md` now requires updating it on every prompt
- [x] `AGENTS.md` — update triggers for all four docs, plus the prompt-logging rules

## Next up

- [ ] Resolve blocking open questions: TypeScript vs. JavaScript (#1), Python env manager (#4)
- [ ] Scaffold `frontend/` — Vue 3 + Vite
- [ ] Scaffold `backend/` — FastAPI + Uvicorn, with `GET /api/health`
- [ ] Sidebar layout + Vue Router, driven by `GET /api/projects`
- [ ] "Hello / Echo" box — first end-to-end round trip
- [ ] `README.md` with one-command startup for each side

## Not started

Everything else. See "Explicitly out of scope for now" in `docs/TECH_STACK.md`.
