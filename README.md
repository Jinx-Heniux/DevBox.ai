# DevBox.ai

An open-source application marketplace and deployment portal: find open-source apps, try them, and run your own copy. Free to use.

> **Status:** early development (milestone M0). Not deployed anywhere. See [`docs/STATUS.md`](docs/STATUS.md).

## Documentation

| File | What it holds |
|---|---|
| [`docs/SPEC.md`](docs/SPEC.md) | **Start here.** The current product in summary — why it exists, constraints, success criteria — and the index of the spec files in [`docs/specs/`](docs/specs/) that hold the requirements and design |
| [`docs/STATUS.md`](docs/STATUS.md) | What is built, and the active change |
| [`docs/changes/`](docs/changes/) | One folder per change, each with its `INTENT.md` and `PLAN.md` |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Answered questions and decisions, with the alternatives declined |
| [`docs/TECH_STACK.md`](docs/TECH_STACK.md) | Technologies and versions |
| [`docs/SECURITY.md`](docs/SECURITY.md) | Threat model and security rules |
| [`docs/REVIEW.md`](docs/REVIEW.md) | Review policy |
| [`AGENTS.md`](AGENTS.md) | Standing instructions for AI agents working on this repo |

## Local development

Requirements: Docker with Compose, [`uv`](https://docs.astral.sh/uv/), Node.js.

```bash
cp .env.example .env        # then edit .env; never commit it
docker compose up -d --wait # local PostgreSQL on 127.0.0.1:5432
```

Backend (from `backend/`):

```bash
uv sync                                      # Python 3.12 and locked dependencies
uv run alembic upgrade head                  # apply migrations
uv run uvicorn app.main:create_app --factory --reload --no-access-log
curl http://127.0.0.1:8000/api/v1/health     # {"status":"ok"}
curl http://127.0.0.1:8000/api/v1/categories # the seeded categories
```

The migrations create a database role, `devbox_app`, and the API always runs as it (`DATABASE_ROLE`), even when `DATABASE_URL` logs in as the database owner. It cannot change the schema or alter the audit log.

Other backend scripts:

```bash
uv run python scripts/bench_apps.py   # NFR-11: GET /apps p95 with 10 000 apps (local only)
uv run python scripts/update_spdx.py  # refresh the bundled OSI licence list; review the diff
```

Backend checks (CI runs the same commands through the `make` targets below):

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy
uv run pytest --cov      # uses a separate <db>_test database on the same server
uv run coverage report --include='app/services/*' --fail-under=85
uv run pip-audit --strict
```

Frontend (from `frontend/`, with the backend running on port 8000):

```bash
npm ci                      # locked versions; see .npmrc (no install scripts, 14-day release age)
npm run dev                 # http://localhost:5173, proxies /api to the backend
```

Frontend checks (CI runs them through the `make` targets below):

```bash
npm run lint && npm run format:check && npm run lint:css && npm run typecheck
npm test                    # Vitest unit tests
npm run api:check           # generated API client matches the backend (npm run api:generate to update)
npm audit --audit-level=high
```

End-to-end tests (Playwright with axe, light and dark). They build the SPA, create and seed a separate `<db>_e2e` database, and start the backend on port 8001 serving the build under the production security headers:

```bash
npx playwright install chromium   # once
npm run e2e                       # needs Postgres up and DATABASE_URL set, as for the backend
```

Every test in the project in one command, from the repo root — Vitest, backend pytest, then the build and Playwright; stops and exits non-zero at the first failure:

```bash
make test                         # parts: make test-unit · make test-backend · make test-e2e
```

A test marked `.only` fails `make test`, so it always runs every test; `npx vitest` and `npx playwright test` still allow `.only` while you work.

Every quality gate (lint, format, complexity, types, secret scan, coverage, API client drift) plus the end-to-end tests, from the repo root. Needs Docker running, for gitleaks:

```bash
make check                        # everything; run before you call work done
make check-quick                  # the same without end-to-end tests (also: make check:quick)
make format                       # fix formatting (Prettier, ruff)
make audit                        # dependency audits (pip-audit, npm audit), as CI runs them
```

CI (`.github/workflows/ci.yml`) calls these same targets, split into parallel jobs: for example `make lint-backend`, `make typecheck-frontend`, `make coverage-backend`, `make api-check`, `make audit-frontend`, `make test-hooks`. Add or change a gate in the `Makefile`, not in the workflow.

Git hooks: install [lefthook](https://lefthook.dev) 2.3.2 (see `docs/TECH_STACK.md` §8), then once per clone:

```bash
lefthook install                  # pre-commit: format staged files, lint, types, gitleaks · commit-msg: "#NNN — " subject
```

The full "clone to running stack" guide is completed at the end of M0 (`SPEC.md` §7.4).

## Reporting a security issue

Please do not open a public issue. A security policy with a private reporting channel is added before the first public deployment (`docs/SECURITY.md` §9).
