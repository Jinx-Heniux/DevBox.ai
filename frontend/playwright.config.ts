// End-to-end tests (PLAN.md §4.3) against the composed stack: local Postgres from
// compose.yaml, and the backend serving the production build from dist/ under the real
// security headers and CSP (SEC-6). Run `npm run build` first; `npm run e2e` does both.
//
// The backend runs on its own port with its own database, <db>_e2e, which
// backend/scripts/e2e_db.py drops, migrates and seeds with fixed data before every run.
import { defineConfig, devices } from '@playwright/test';

const PORT = 8001;
const BASE_URL = `http://127.0.0.1:${PORT}`;

export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  workers: process.env.CI ? 2 : undefined,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL: BASE_URL,
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: {
    cwd: '../backend',
    command:
      'export DATABASE_URL="$(uv run --locked python scripts/e2e_db.py)" && ' +
      `exec uv run --locked uvicorn app.main:create_app --factory --host 127.0.0.1 --port ${PORT} --no-access-log`,
    url: `${BASE_URL}/api/v1/health`,
    env: {
      ENVIRONMENT: 'test',
      FRONTEND_DIST: new URL('./dist', import.meta.url).pathname,
    },
    reuseExistingServer: false,
    timeout: 120_000,
    stdout: 'ignore',
    stderr: 'pipe',
  },
});
