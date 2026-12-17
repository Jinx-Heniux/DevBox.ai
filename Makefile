# One entry point for the whole test suite. Each part runs with its own package's tooling.
# Needs: local Postgres up (docker compose up -d), .env filled in, Chromium for Playwright
# (cd frontend && npx playwright install chromium). Stops at, and exits non-zero on, the first failure.
# A test marked .only fails the run here, so the gate always runs every test; npx vitest and
# npx playwright test still allow .only while you work.

.PHONY: test test-unit test-backend test-e2e
.NOTPARALLEL:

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
