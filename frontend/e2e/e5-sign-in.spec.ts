// E5 — sign-in and sign-out (FR-6, FR-7, FR-21, D-19, §7.4 (3)) through the test-only fake
// GitHub (e2e/fake-github.ts, SEC-17). Each test signs in as its own GitHub login, so tests can
// run in parallel without sharing a user.
import type { Page } from '@playwright/test';

import { expect, expectAccessible, expectNoCspViolations, settled, test } from './fixtures';

/** On the fake GitHub's authorize page: approve as `login`, or cancel. */
async function authorizeOnGitHub(page: Page, login: string, name = ''): Promise<void> {
  await expect(page.getByRole('heading', { name: /Authorize DevBox\.ai/ })).toBeVisible();
  await page.getByLabel('GitHub login').fill(login);
  await page.getByLabel('Display name').fill(name);
  await page.getByRole('button', { name: 'Authorize' }).click();
}

async function cancelOnGitHub(page: Page): Promise<void> {
  await expect(page.getByRole('heading', { name: /Authorize DevBox\.ai/ })).toBeVisible();
  await page.getByRole('button', { name: 'Cancel' }).click();
}

const site = (page: Page) => page.getByRole('navigation', { name: 'Site' });

test('a visitor signs in from the Home panel, lands on the register form and signs out', async ({
  page,
  cspViolations,
}) => {
  await page.goto('/');
  await settled(page);
  await expect(page.getByRole('link', { name: 'Sign in with GitHub' })).toBeVisible();
  await expect(site(page).getByRole('heading', { name: 'Provider' })).toHaveCount(0);

  await page
    .getByRole('region', { name: 'Maintain an open-source app?' })
    .getByRole('link', { name: 'Register an app' })
    .click();
  await authorizeOnGitHub(page, 'e5-provider', 'Ada Lovelace');

  // next= brought the browser back to the register form's address. The form itself arrives with
  // provider flows (M0 step 8); until then that address shows Not found.
  await expect(page).toHaveURL('/provider/apps/new');

  await page.goto('/');
  await settled(page);
  const provider = site(page).getByRole('list', { name: 'Provider' });
  await expect(provider.getByRole('link')).toHaveText(['My apps', 'Register an app']);
  await expect(page.getByText('Ada Lovelace')).toBeVisible();
  await expect(page.getByText('@e5-provider')).toBeVisible();
  await expect(page.locator('.avatar')).toHaveText('AL');
  await expect(page.getByRole('link', { name: 'Sign in with GitHub' })).toHaveCount(0);
  await expectAccessible(page);
  await expectNoCspViolations(cspViolations);

  await page.getByRole('button', { name: 'Sign out' }).click();
  await expect(page.getByRole('link', { name: 'Sign in with GitHub' })).toBeVisible();
  await expect(site(page).getByRole('heading', { name: 'Provider' })).toHaveCount(0);
  expect((await page.request.get('/api/v1/me')).status()).toBe(401);

  await page.reload();
  await settled(page);
  await expect(page.getByRole('link', { name: 'Sign in with GitHub' })).toBeVisible();
  await expectNoCspViolations(cspViolations);
});

test('signing in from the sidebar returns to the page it started from', async ({ page }) => {
  await page.goto('/apps?sort=name');
  await settled(page);
  await page.getByRole('link', { name: 'Sign in with GitHub' }).click();
  await authorizeOnGitHub(page, 'e5-returner');

  await expect(page).toHaveURL('/apps?sort=name');
  await expect(page.getByText('@e5-returner')).toBeVisible();
  await expect(site(page).getByRole('heading', { name: 'Provider' })).toBeVisible();
});

test('a cancelled sign-in says so and can be tried again', async ({ page, cspViolations }) => {
  await page.goto('/categories');
  await settled(page);
  await page.getByRole('link', { name: 'Sign in with GitHub' }).click();
  await cancelOnGitHub(page);

  await expect(page).toHaveURL('/categories?sign_in=failed');
  const notice = page.getByRole('alert');
  await expect(notice).toHaveText(/Sign-in did not complete\. Try again\./);
  await settled(page);
  await expectAccessible(page);
  await expectNoCspViolations(cspViolations);
  expect((await page.request.get('/api/v1/me')).status()).toBe(401);

  await notice.getByRole('link', { name: 'Sign in with GitHub' }).click();
  await authorizeOnGitHub(page, 'e5-retry');

  await expect(page).toHaveURL('/categories');
  await expect(page.getByRole('alert')).toHaveCount(0);
  await expect(page.getByText('@e5-retry')).toBeVisible();
});
