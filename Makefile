# One entry point for every test and quality gate (TECH_STACK.md §7). Each part runs with its own
# package's tooling. CI (.github/workflows/ci.yml) calls these same targets, so a gate is defined
# once, here, and runs the same way locally and in CI.
# Needs: local Postgres up (docker compose up -d), .env filled in, Docker (for gitleaks), and
# Chromium for Playwright (cd frontend && npx playwright install chromium).
# Every target stops at, and exits non-zero on, the first failure; `make -k check` runs the rest
# anyway so you see every failure at once.
# A test marked .only fails the run here, so the gate always runs every test; npx vitest and
# npx playwright test still allow .only while you work.

.PHONY: check check-quick check\:quick format lint lint-frontend lint-backend lint-tools typecheck \
	typecheck-frontend typecheck-backend typecheck-tools secrets coverage-unit coverage-backend api-check \
	test-hooks spec-check audit audit-frontend audit-backend test test-unit test-backend test-e2e
.NOTPARALLEL:

## Python tooling outside backend/ (scripts/, .claude/hooks/), checked with backend's pinned ruff
## and mypy; ruff reads ruff.toml at the repo root
TOOLS_PY := scripts .claude/hooks
TOOLS_RUN := uv run --locked --project backend

## Every gate, then the end-to-end tests. Run before you call work done.
check: check-quick test-e2e

## Every gate except the end-to-end tests (fast feedback while you work)
check-quick: lint typecheck secrets coverage-unit coverage-backend test-hooks spec-check api-check

## Same as check-quick, under the name with a colon
check\:quick: check-quick

## Fix formatting and import order (Prettier, ruff format, ruff's import sorting)
format:
	cd frontend && npx prettier --write .
	cd backend && uv run --locked ruff check --select I --fix . && uv run --locked ruff format .
	$(TOOLS_RUN) ruff check --select I --fix $(TOOLS_PY) && $(TOOLS_RUN) ruff format $(TOOLS_PY)

## Lint and format checks: ESLint (TypeScript, Vue, accessibility, complexity ≤ 10),
## Prettier, stylelint, ruff (incl. complexity ≤ 10 via C901) on backend/, scripts/ and .claude/hooks/
lint: lint-frontend lint-backend lint-tools

lint-frontend:
	cd frontend && npx eslint --max-warnings 0 . && npx prettier --check . && npm run lint:css

lint-backend:
	cd backend && uv run --locked ruff format --check . && uv run --locked ruff check .

lint-tools:
	$(TOOLS_RUN) ruff format --check $(TOOLS_PY) && $(TOOLS_RUN) ruff check $(TOOLS_PY)

## Type checks: vue-tsc (frontend, including .vue files) and mypy strict (backend, scripts/,
## .claude/hooks/)
typecheck: typecheck-frontend typecheck-backend typecheck-tools

typecheck-frontend:
	cd frontend && npm run typecheck

typecheck-backend:
	cd backend && uv run --locked mypy

## --config-file= reads no config file, so a user-level mypy config cannot change the result;
## the Python version matches backend/pyproject.toml
typecheck-tools:
	$(TOOLS_RUN) mypy --config-file= --strict --python-version 3.12 $(TOOLS_PY)

## Secret scan of the history and the working tree; git-ignored files such as .env are skipped
secrets:
	scripts/secret-scan.sh

## Frontend unit tests with coverage ≥ 80 % lines, statements, functions and branches
coverage-unit:
	cd frontend && npm run test:coverage -- --allowOnly=false

## Backend tests with coverage ≥ 85 % on app/services and app/auth (NFR-9).
## The tests include alembic check and the upgrade → downgrade -1 → upgrade round trip (NFR-7,
## tests/test_db_harness.py).
coverage-backend:
	cd backend && uv run --locked pytest --cov --cov-report=term-missing:skip-covered \
		&& uv run --locked coverage report --include='app/services/*,app/auth/*' --fail-under=85

## Generated API client matches the backend OpenAPI schema (NFR-6)
api-check:
	cd frontend && npm run api:check

## Tests for the coding-agent hooks in .claude/hooks (env guard, Bash guard, turn gate)
test-hooks:
	python3 -m unittest discover -s .claude/hooks

## Spec files agree with the index in docs/SPEC.md §0.1: every file indexed, each requirement ID
## and section number defined once, relative links resolve (scripts/check_spec.py); every prompt in
## docs/PROMPT_LOG.md closes where it should (scripts/check_prompt_log.py); plus their tests
spec-check:
	python3 -m unittest discover -s scripts -p 'test_*.py'
	python3 scripts/check_spec.py
	python3 scripts/check_prompt_log.py

## Dependency audits (pip-audit, npm audit at high and above). They query live advisory
## databases, so their result can change without any change here; CI runs them on every PR.
audit: audit-backend audit-frontend

audit-backend:
	cd backend && uv run --locked pip-audit --strict --progress-spinner off

audit-frontend:
	cd frontend && npm audit --audit-level=high

## Every test: frontend unit, backend, then end-to-end (slowest last)
test: test-unit test-backend test-e2e

## Frontend unit tests (Vitest)
test-unit:
	cd frontend && npm test -- --allowOnly=false

## Backend tests (pytest against a real Postgres, <db>_test)
test-backend:
	cd backend && uv run --locked pytest

## End-to-end tests (production build + Playwright with axe, <db>_e2e)
test-e2e:
	cd frontend && npm run e2e -- --forbid-only
