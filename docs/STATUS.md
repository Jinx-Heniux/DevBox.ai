# Status

_Last updated: 2027-01-01_

## Active change

**[`docs/changes/001-m0-catalog-and-accounts/`](changes/001-m0-catalog-and-accounts/)** — read its `INTENT.md` and `PLAN.md` after `SPEC.md`, then the spec files in `docs/specs/` that its `INTENT.md` names. Next: [`002-m1-packaging-self-host`](changes/002-m1-packaging-self-host/) (proposed). Proposed and not accepted: `003` (M2 demos), `004` (M3 user's cloud), `005` (M4 operate at scale). Done: `000-founding`.

## Current phase

**M0 — Catalog and accounts.** Building — change `001` plan phases 1 and 2 (steps 2–6) built and merged into `main`; review fixes from #035 merged (PR #7); phase 3 (sign-in, step 7) built and merged: 7a (backend, PR #17) and 7b (frontend, PR #18); step 8 (provider flows) is next. Review fixes from #054 (the `bash_guard.py` global-option and error-path gaps, this file) are on branch `review-fixes-bash-guard-status`, not merged. On 2026-12-12 DevBox.ai was re-founded as a real product — an open-source app marketplace with public demo and private instance deployment (`PROMPT_LOG.md` #015).

## Milestones

| Milestone | Scope | State |
|---|---|---|
| M0 | Catalog and accounts — browse, search, GitHub sign-in, provider listings, reports, admin takedown, audit log | Building: steps 2–7 merged; steps 8–10 to go |
| M1 | Packaging and self-host — releases, `devbox.yaml`, image digests and scans, maintainer verification, Compose bundle — **first public launch** | Spec accepted for engineering (`SPEC.md` §8, change `002`), awaiting owner decisions |
| M2 | Public demo instances — DevBox-hosted Kubernetes, isolation, quotas, expiry | Proposed (change `003`); not build-ready |
| M3 | Private instances in the user's own cloud — federated credentials, per-cloud adapters | Proposed (change `004`); not build-ready |
| M4 | Operate at scale — more clouds, upgrades, backups, metrics | Proposed (change `005`), outline only |

## Done

- [x] Repo initialised; `AGENTS.md` with documentation and prompt-logging rules
- [x] `docs/PROMPT_LOG.md` — verbatim log of every prompt, one entry per task
- [x] Product re-founding (#015): `INTENT.md`, `TECH_STACK.md`, `SPEC.md` (M0) and `STATUS.md` rewritten; `SECURITY.md` created; `AGENTS.md` given engineering standards and infrastructure guardrails. Decisions: DevBox-hosted public demos (Q24); self-host bundle then user's own cloud for private instances (Q25); cloud chosen by users (Q26); TypeScript + component library (Q27); prompt log and AI-native SDLC kept as engineering practice (Q19)
- [x] Intent refined by interview (#016), answers delegated to the agent and awaiting owner review: launch at M1 (Q37); community listings with maintainer verification (Q38); technical self-hosters first (Q39); scanned + signed images, demo egress blocked (Q40); measurable targets S1–S6 (Q41); EU region and a hard demo budget cap (Q29, partly). `SECURITY.md` T4, T5, T7 updated to match
- [x] Full requirements and design spec (#017): `SPEC.md` rewritten to cover M0 and M1 build-ready, M2–M4 as design direction; cross-cutting security (SEC-n), privacy (PRIV-n) and UX (UX-n) requirements; brand colours measured against WCAG AA; 13 policy conflicts (C-1 – C-13) and 15 owner decisions (D-1 – D-15) recorded
- [x] Self-review of `SPEC.md` against requirements and design practice (#018); findings L1–L11 recorded, L1 and L3 fixed in #020
- [x] `SPEC.md` §1.1 removed; reserved-tables rule moved to §12 (#019)
- [x] Docs aligned with `SPEC.md` where no owner decision is needed (#020): `AGENTS.md`, `STATUS.md`, `TECH_STACK.md`, `SECURITY.md` (boundaries 7–8, scanner and self-host bundle threats T13–T14), `INTENT.md`
- [x] M0-blocking decisions made by the owner (#021): PrimeVue unstyled (D-1, Q30), self-hosted fonts (D-2), accessible brand variants with brand skill updated (D-3), `SPEC.md` §5 adopted as UX standard (D-4), Postgres job table worker in M1 (D-13), no email and initials for avatars (D-14)
- [x] Prompt log can be taken off the record with `[off]` or `log off` / `log on`; work is always logged (#023)
- [x] Three Home page mockups in `docs/mockups/` (A search first, B catalog first, C how it works), with light, dark and phone screenshots (#024); owner chose mockup D, a mix of A and C (`home-d-mix-a-c.html`); carried into `SPEC.md` as FR-21 (Home) and FR-22 (`/categories`), with Home copy in §6.4 and `app_count` on `GET /categories` (#025)
- [x] Build plan for M0 and M1 in `docs/PLAN.md` (#027): files that change, seven phases mapped to `SPEC.md` §17, risks R1–R16, unit/API tests and end-to-end specs E1–E19. Owner decided the one question it raised: CI tests sign-in against a test-only fake GitHub server (D-16, SEC-17)
- [x] Build preconditions (#028): `uv` 0.13.15 installed; development GitHub OAuth app registered by the owner; PrimeVue CSP spike run — PrimeVue injects styles at runtime and 5.x is no longer MIT, so D-1 was revised to PrimeVue 4.5.5 with a three-hash `style-src` allowlist. Phase 0 removed from `PLAN.md`
- [x] M0 step 2, repo skeleton (#029, committed): `compose.yaml` (Postgres 17.12, localhost only), `.env.example`, `.gitignore`, `.gitleaks.toml`, CI workflow (gitleaks over full history, compose start-up check), `README.md` stub
- [x] M0 step 3, backend skeleton (#029, committed): settings, async DB session, Alembic with a baseline revision, `GET /api/v1/health`, JSON logs with redaction and request ids, security headers with the SPEC §3 CSP, `/docs` off in production; pytest harness on a real Postgres (43 tests); backend CI job
- [x] M0 step 4, catalog data and API (#029, signed off; merged, PR #3): migration `0002` with `users`, `categories` (8 seeded from `INTENT.md`), `apps` (weighted full-text `search_vector` + GIN, verification columns reserved), `audit_events`, `audit_event_context`, `rate_limit_buckets`; application role `devbox_app` with least-privilege grants, append-only on `audit_events`; `GET /categories`, `GET /apps`, `GET /apps/{slug}`; `app/audit.py`; bundled OSI licence list (SPDX 3.29.0) and `scripts/update_spdx.py`; `scripts/bench_apps.py` (p95 84 ms at 10 000 apps, NFR-11); SEC-8 import-rule test; services coverage gate in CI; 159 tests
- [x] M0 steps 5–6, frontend skeleton and browse pages (#031, merged, PR #4): `frontend/` with Vue 3 + TypeScript 5.9 + Vite, Vue Router, Pinia, PrimeVue 4.5.5 unstyled (Select themed by pass-through classes), `tokens.css` and self-hosted fonts, generated `openapi-fetch` client with CSRF middleware and a CI drift check, sidebar layout with skip link and a top bar below 768 px; Home (FR-21), Categories (FR-22), Marketplace with URL-held search, category and tag filters, sort and pages (FR-2 – FR-4), App detail with the allowlisted Markdown → VNode renderer (FR-5, FR-18, SEC-7), Not found; loading, empty and error states (UX-3). Backend serves the built SPA under its security headers (`FRONTEND_DIST`), `scripts/export_openapi.py`, `scripts/e2e_db.py`. Tests: backend 178 (19 new), Vitest 72, Playwright 47 (E1–E4, axe in both themes, zero CSP violations). CI: frontend and e2e jobs; npm supply-chain controls in `frontend/.npmrc`
- [x] One command for every test (#032, merged, PR #5): `make test` at the repo root (new `Makefile`) runs Vitest, backend pytest, then the build and Playwright, and stops with a non-zero exit at the first failure; a test marked `.only` fails it. Parts: `make test-unit`, `make test-backend`, `make test-e2e`. `frontend/package.json` and CI unchanged. GNU Make recorded in `TECH_STACK.md`; rule in `AGENTS.md`, `README.md` updated. Run: Vitest 72, pytest 178, Playwright 47, all passing
- [x] Home page checked against mockup D with Playwright (#033, merged, PR #6): light, dark and phone match; the "All categories" and "See all apps" arrows now use the mockup's icon beside the label. Expected differences kept: seeded data, locale dates (UX-13), linked tags (FR-3), no sidebar sign-in button until M0 step 7
- [x] Documentation reorganised for future changes (#037): `SPEC.md` is now the current product and the first file to read (founding problem, concepts, constraints and S1–S6 in §1; open questions and decisions in §16); one folder per change under `docs/changes/` with `INTENT.md` and `PLAN.md` — founding intent frozen in `000`, M0 plan in `001`, M1 plan in `002`, M2–M4 as proposed `003`–`005`; answered questions and decisions in new `DECISIONS.md`; `AGENTS.md` reading order and change workflow; `REVIEW.md` flags code that `SPEC.md` does not describe. No requirement changed (merged, PR #8)
- [x] One command for every quality gate (#039, merged, PR #9): `make check` (lint, format, complexity ≤ 10, vue-tsc and mypy, gitleaks over history and working tree, Vitest coverage ≥ 80 %, backend coverage ≥ 85 % on `services/`, API client drift, then Playwright), `make check-quick` (alias `check:quick`) without e2e, `make format`, `make audit`. Accessibility lint added (`eslint-plugin-vuejs-accessibility`). The Markdown renderer was split to meet the complexity limit, and Previous/Next pagination links no longer claim `aria-current="page"`. New page, router and layout unit tests. CI mirrors the ESLint and coverage gates. Run: Vitest 109 (coverage 97 % lines, 93 % branches), pytest 202, Playwright 47, all passing. The pre-existing `domutils` advisory is fixed by a scoped npm override (#040)
- [x] Git and coding-agent hooks (#041, merged, PR #10): lefthook 2.3.2 `pre-commit` (format staged files, then ESLint, stylelint, ruff, vue-tsc, mypy, gitleaks on the staged changes) and `commit-msg` (`#NNN — ` subject); Claude Code hooks in `.claude/settings.json` — `.env` guard, Bash guard (force-push, push to `main`, merges, hook skipping denied; infrastructure, cloud and data deletion ask), format on edit, and a turn gate (prompt log, `make check-quick` when code changed, blocks once). Hook tests in `.claude/hooks/test_hooks.py`, run by `make check-quick`
- [x] CI calls the Makefile targets (#042, merged, PR #11): each CI step runs the same `make` target as `make check` (new split targets `typecheck-frontend`/`-backend`, `audit-frontend`/`-backend`, `api-check`); new Repo hygiene job runs the hook tests and checks PR commit subjects (`#NNN — `); CI's duplicate migration step dropped (the backend tests already run it); `workflow_dispatch` trigger
- [x] Harness improvement loop (#043, merged, PR #12): `docs/IMPROVE.md` — run after every pull request's review fixes; act on a mistake the second time, or the first time for security, secrets or data scoping; strongest fix first (tool, test, hook, review check, text); mistakes ledger; milestone retrospective. Pointers in `AGENTS.md` and `REVIEW.md`
- [x] Project subagents (#044, merged, PR #13): `.claude/agents/reviewer.md` (Sonnet, reviews a branch against `REVIEW.md`, read-only by a hook in `.claude/hooks/readonly_bash.py` with tests) and `.claude/agents/ui-check.md` (Sonnet, Playwright MCP, light / dark / phone screenshots in `.playwright-mcp/`, checked against `SPEC.md` §5–§6 and the brand skill). `.mcp.json` pins `@playwright/mcp@0.0.87` with `--output-dir .playwright-mcp`. Pointers in `AGENTS.md`, `REVIEW.md` and `TECH_STACK.md`. The turn gate no longer treats a subagent's report or a task notification as a new prompt. Follow-ups from the first run: `IMPROVE.md` "act" means propose and wait, hook blocks go in the prompt-log `Notes`, `STATUS.md` PR numbers only once merged
- [x] Spec split into area files (#045, merged, PR #14): `SPEC.md` keeps the summary (§0, §1.1, §1.3, §1.5, §1.7 – §1.9, §9 – §11, §17) and an index (§0.1); the rest moved word for word to 13 files in `docs/specs/`, keeping their section numbers so existing `SPEC.md §n` references still resolve. `AGENTS.md`, `REVIEW.md`, the `reviewer` and `ui-check` subagents, `STANDARDS.md`, `IMPROVE.md`, `TECH_STACK.md`, `SECURITY.md` and `README.md` now point agents to `SPEC.md` first and then only the spec files a change touches. No requirement changed, no code changed
- [x] Ruff and mypy strict on the Python in `scripts/` and `.claude/hooks/` (#046, merged, PR #15): `make lint-tools` and `make typecheck-tools` in `make lint`, `make typecheck`, CI's Backend job and lefthook; repo-root `ruff.toml` extends the backend's rules; existing findings fixed without behaviour changes
- [x] Roles rewritten as roles plus relationships (#047, merged, PR #16): `docs/specs/product.md` §1.4 now names three roles (visitor, signed-in user, admin) and three relationships (provider of an app, verified maintainer of an app, owner of an instance), each with the requirements that grant it; `SPEC.md` §1.1 says providers and users are relationships, not kinds of account, and drops "app developers and maintainers", which disagreed with §1.4 — wording only. Then, on the owner's go-ahead, requirement changes (still no code): D-5 decided (sign-in to start a demo; C-10 resolved), Q38 confirmed (FR-8 and §1.4 lose their [AD] marker), D-17 decided (no public sharing of private instances through DevBox; added to §1.9 non-goals), "bring your own repo" parked under §1.9 ideas, FR-48 licence cross-check added to M1 (change `002`, plan step 14; results in an insert-only `license_checks` table in §12.2, the worker's grants in NFR-30, the `license_check` field in §13.2 and the warning's screens in §14.1), `SECURITY.md` §3 actors aligned (admin added). Then Q37, Q39 – Q41 confirmed: their [AD] markers removed, D-15 narrowed to the EU region and the €150 cap (Q29)
- [x] Glossary (#048, merged, PR #16): `docs/GLOSSARY.md` explains the symbols and markers (§, †, [AD], [P], ✅ ❌ ⏸, → ⇄), every ID prefix (FR, NFR, SEC, PRIV, UX, S, Q, D, C, T, boundaries, rules, M, steps, phases, R vs R-n, E, L, #NNN, PR #N), product terms (listing, community listing, maintainer-verified, provider, roles and relationships, …), process terms and abbreviations; linked from `SPEC.md` §0. It explains and does not decide; the spec wins
- [x] M0 step 7a, sign-in backend (#049, merged, PR #17): migration `0004` with `sessions` and `oauth_states`; GitHub OAuth with no scopes, single-use hashed state bound to the browser by a cookie (login CSRF, D-20, found by the `reviewer`), PKCE S256, relative-only `next`, and a failed sign-in returning to `next` with `sign_in=failed` (D-19); `httpx` instead of Authlib (D-18); session cookie (`__Host-` and `Secure` on https), rotation, 24 h idle and 14 d absolute expiry; CSRF token plus exact `Origin` in `require_writer`, with a test that every write route uses it; Postgres rate limits (sign-in 10/min per IP stored hashed, writes 60/min per user); `GET /me`, `POST /auth/logout`; `user.sign_in` / `user.sign_out` audited; app detail now sees the signed-in viewer (FR-5); test-only fake GitHub and the production refusal (SEC-17). Audit rollback tested for sign-in and sign-out. PRIV-1 lists the avatar URL and the hashed rate-limit IP (D-21). Coverage gate now includes `app/auth/`. `SECURITY.md` boundary 6, T1 and T3 updated
- [x] M0 step 7b, sign-in frontend (#051, merged, PR #18): Pinia session store (`stores/session.ts`) loading `GET /me` once and setting the CSRF token; "Sign in with GitHub" at the foot of the sidebar (mockup D) returning to the current page; the Provider group (My apps, Register an app) once signed in; the user's initials, name and handle with Sign out (FR-7, D-14); the "Sign-in did not complete" notice on `?sign_in=failed` with a retry that drops the flag (D-19); the Home panel's Register an app goes through sign-in for visitors (FR-21). The e2e fake GitHub (`frontend/e2e/fake-github.ts`, SEC-17) and E5 (three specs: Home panel → register form → sign-out; sidebar sign-in back to the same page; cancelled sign-in and retry). Run: Vitest 130, pytest 312, Playwright 50, all passing
- [x] Bash guard hook tests run in throwaway repos, one per branch (#052, merged, PRs #19 and #20): `.claude/hooks/test_hooks.py` builds a repo on `feature` and on `main` for each guard case, so the verdicts no longer depend on the branch CI or a developer has checked out; `master` and `main-fix` pinned; `IMPROVE.md` ledger row for branch-dependent hook tests
- [x] Frontend audit fixed (#053, merged, PR #19): `js-yaml` 4.3.3 (high advisory GHSA-2xrw-5p2q-h55j), lockfile only; the five moderate dev-only advisories are accepted and re-checked after 2027-01-08 (`TECH_STACK.md` §10)
- [x] Review fixes to the bash guard and this file (#054, on `review-fixes-bash-guard-status`, not merged): the ask rule for `git merge`, `git pull` and `git rebase` accepts any git global option before the subcommand, reads the command with its shell quoting undone (`git "merge"`, `"git" pull`, escaped, `$'…'` and backtick words), reads the commands inside `$(…)`, backticks, `sh -c` (also `-lc`, `--login -c`, `-o pipefail -c`, `-ce`, `-c --`), `eval` and a here-string on their own, to four levels deep, and asks on `-c alias.x=merge`; the deny and ask rules for pushes, hooks and infrastructure read quoted words the same way; the option pattern can no longer backtrack exponentially (a run of `-C` words once took minutes and would have hit the hook's 10 s timeout); an error inside `bash_guard.py` (bad input, unreadable branch) denies instead of letting the command run. What the hook still does not see is listed in its docstring (run-time-built commands, config-file aliases, a hook timeout or kill). The deny and ask rules are linear-time steps (each word is found after the end of the previous one; `git push git push …` took 15 s at 4 KB with the old single regexes), a stress test (`BashGuardStressTest`) feeds every rule long runs of its own words, read from its patterns, and 342 runs of 18 generic words; a command longer than 8000 characters asks (the rules scan from every `git` or `sh` word to the end, so 24 KB of `sh -o sh -o …` took 6 s and 28 KB of `git -C git …` 14 s, past the hook's timeout); hook tests: 53 (eight `reviewer` passes; the eighth found nothing Important), of which dozens of subtests fail on the old hook; hang tests guard the git option walk, the shell flag walk (28 repeated `--a` once took over 10 s) and the nesting depth; the heredoc false positive is pinned by a test; this file brought up to date
- [x] Carried over and still valid: Vue 3 + Vite + Vue Router, FastAPI + Pydantic v2 + Uvicorn, `uv`, brand tokens, fonts and contrast fixes, lockfile version policy

## Review findings (#035, 2026-12-21)

Whole-project review against `docs/REVIEW.md` on branch `m0-steps-5-6-deploy` (same commit as `main`). All seven fixed and committed on that branch (not pushed, no PR yet); `make test` passes (Vitest 83, pytest 201, Playwright 47).

| # | Pass | Severity | Finding | State |
|---|---|---|---|---|
| R-1 | Bugs | Important | Prefix search misses partial words that run past the English stem: `analyti` does not find "Analytics", `monitori` does not find "Monitoring" (FR-3; `services/catalog.py`) | Fixed: migration `0003` adds unstemmed (`simple`) words to `search_vector`; each term matches either form; NFR-11 benchmark p95 55 ms |
| R-2 | Bugs | Minor | A search made only of stop words (`the`, `about`) returns no apps instead of being treated as a word prefix | Fixed by the same change: a stop word matches as a plain prefix |
| R-3 | Bugs | Minor | The SPA fallback answers a missing `/assets/*` file with `index.html` and 200, so a stale tab after a deploy gets HTML for a script (`app/spa.py`) | Fixed: `/assets/` added to the paths the fallback never answers |
| R-4 | Security | Minor (latent until step 8) | `ExternalLink` puts `repo_url` and `homepage_url` into `href` unchecked; a `javascript:` URL in the database would run (SEC-7, T3) | Fixed: `ExternalLink` renders non-`https:` targets as text (`src/lib/urls.ts`, shared with the Markdown renderer) |
| R-5 | Security | Minor | The SEC-8 import-rule test misses `import sqlalchemy`, `from sqlalchemy import sql` and `sqlalchemy.future` | Fixed: the rule is now an allowlist (`AsyncSession`, `get_session`), with a test per bypass |
| R-6 | Docs | Minor | `STATUS.md` out of date: current phase names branch `m0-steps-5-6-frontend`, #031–#033 marked "not merged" (PRs #4–#6 are merged), M0 milestone row still "spec build-ready" | Fixed |
| R-7 | Docs | Minor | `PLAN.md` §1 says the repo "currently holds only `AGENTS.md`, `docs/` and `.claude/`" | Fixed |

Second review after the fixes (#036, 2026-12-21): no Important findings. Reported only; not fixed yet.

| # | Pass | Severity | Finding | State |
|---|---|---|---|---|
| R-8 | Bugs | Minor | Nothing checks that the `search_vector` expression in the database matches `SEARCH_VECTOR_SQL` in `app/db/models.py`; `alembic check` cannot see generated-column changes, so a model edit without a migration would pass CI | Open |
| R-9 | Security | Minor | The SEC-8 rule's docstring (`tests/test_scoping_rule.py`) says every other import form fails, but `import app` plus `app.db.models.App`, or a model reached through a service module, still gets through; an import check cannot block attribute access, so the docstring should say so | Open |
| R-10 | Spec / Plan | Minor (risk) | Migration `0003` (`SET EXPRESSION`) rewrites `apps` under a table lock; harmless locally, but on a large production table reads wait until it finishes. State it as a risk in the PR | Open |

## Superseded

- #001–#013 — the learning "boxes" design (six domains, box shell, Hello / Echo inside the portal)
- #014 — the learning marketplace (seeded catalog, launch links, SQLite in Phase 1, JavaScript, hand-written CSS)

## Decisions that unblock scaffolding

- **Vue 3 + TypeScript + Vite + Pinia**, **PrimeVue 4.5.5** (unstyled mode, exact pin) themed with brand tokens; CSP allows its runtime styles by hash
- **Self-hosted brand fonts**; accessible brand colour variants; `SPEC.md` §5 is the UX standard
- **No email collected**; provider avatars shown as initials
- **FastAPI + Postgres + SQLAlchemy 2.x + Alembic**, API under `/api/v1`
- **GitHub OAuth** sign-in with server-side sessions (Proposed)
- **Tests and CI from the first commit** — all gates in `TECH_STACK.md` §7
- **Docker Compose** for local Postgres (Docker 29.7.2 installed)
- **`uv`** 0.13.15 installed

## Next up

Matches the plans of changes `001` (M0, steps 7–10) and `002` (M1, steps 11–18).

- [ ] Owner review of `SPEC.md` — remaining decisions D-6 – D-12, D-15 (EU region and €150 cap, Q29; §16) and the open conflicts in §15.1
- [ ] After the decisions: align the docs with them — `SECURITY.md` (community release approval, demo isolation details, PRIV-3 table split, SEC-16, data-protection changes, retention once confirmed), `TECH_STACK.md` (worker in M1, fonts, the Proposed dependencies, extra quality gates), and record each answer in `DECISIONS.md`
- [x] GitHub sign-in, sessions, CSRF (step 7: 7a merged, PR #17; 7b merged, PR #18)
- [ ] Provider flows with cross-tenant tests (step 8, next)
- [ ] Reports, admin CLI, takedown and audit log
- [ ] M0 security review and acceptance run

**M1** (change `002`, steps 11–18)

- [ ] Manifest schema v1 and validator; `examples/hello-echo`
- [ ] Job table and worker; Trivy scanning
- [ ] Releases: repository and community, admin approval, rescans
- [ ] Maintainer verification and claiming
- [ ] Compose bundle and deploy page; CI check for S1
- [ ] Account export and deletion; privacy and terms pages
- [ ] Infrastructure as code for the public deployment (applied only with owner approval)
- [ ] M1 security review, launch gates, acceptance

## Open questions blocking later milestones

Q5 status updates, polling proposed (M2) · Q29 hosting and demo budget (before launch / M2) · Q31 job runner (M2) · Q32 IaC tool (M3) · Q33 first cloud adapter (M3) · Q34 moderation and terms (before launch) · Q36 DevBox.ai's own licence (before the repo is public as a product).

Other M1 launch gates (`SPEC.md` §8.9; open questions in §16.2): retention periods confirmed, privacy notice published, repository security policy with private reporting, M1 security review with no open high or critical findings, catalog seeded.
