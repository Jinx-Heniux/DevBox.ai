# One entry point for every test and quality gate (TECH_STACK.md §7). Each part runs with its own
# package's tooling.
# Needs: local Postgres up (docker compose up -d), .env filled in, Docker (for gitleaks), and
# Chromium for Playwright (cd frontend && npx playwright install chromium).
# Every target stops at, and exits non-zero on, the first failure; `make -k check` runs the rest
# anyway so you see every failure at once.
# A test marked .only fails the run here, so the gate always runs every test; npx vitest and
# npx playwright test still allow .only while you work.

.PHONY: check check-quick check\:quick format lint lint-frontend lint-backend typecheck secrets \
	coverage-unit coverage-backend test-hooks audit test test-unit test-backend test-e2e
.NOTPARALLEL:

## Every gate, then the end-to-end tests. Run before you call work done.
check: check-quick test-e2e

## Every gate except the end-to-end tests (fast feedback while you work)
check-quick: lint typecheck secrets coverage-unit coverage-backend test-hooks
	cd frontend && npm run api:check

## Same as check-quick, under the name with a colon
check\:quick: check-quick

## Fix formatting and import order (Prettier, ruff format, ruff's import sorting)
format:
	cd frontend && npx prettier --write .
	cd backend && uv run --locked ruff check --select I --fix . && uv run --locked ruff format .

## Lint and format checks: ESLint (TypeScript, Vue, accessibility, complexity ≤ 10),
## Prettier, stylelint, ruff (incl. complexity ≤ 10 via C901)
lint: lint-frontend lint-backend

lint-frontend:
	cd frontend && npx eslint --max-warnings 0 . && npx prettier --check . && npm run lint:css

lint-backend:
	cd backend && uv run --locked ruff format --check . && uv run --locked ruff check .

## Type checks: vue-tsc (frontend, including .vue files) and mypy strict (backend)
typecheck:
	cd frontend && npm run typecheck
	cd backend && uv run --locked mypy

## Secret scan of the history and the working tree; git-ignored files such as .env are skipped
secrets:
	scripts/secret-scan.sh

## Frontend unit tests with coverage ≥ 80 % lines, statements, functions and branches
coverage-unit:
	cd frontend && npm run test:coverage -- --allowOnly=false

## Backend tests with coverage ≥ 85 % on app/services (NFR-9; app/auth joins when it exists)
coverage-backend:
	cd backend && uv run --locked pytest --cov --cov-report=term-missing:skip-covered \
		&& uv run --locked coverage report --include='app/services/*' --fail-under=85

## Tests for the coding-agent hooks in .claude/hooks (env guard, Bash guard, turn gate)
test-hooks:
	python3 -m unittest discover -s .claude/hooks

## Dependency audits (pip-audit, npm audit at high and above). They query live advisory
## databases, so their result can change without any change here; CI runs them on every PR.
audit:
	cd backend && uv run --locked pip-audit --strict --progress-spinner off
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
