// E2 — Home (FR-21, SPEC.md §6.4). Seed data: 30 published apps (backend/scripts/e2e_db.py).
import { expect, settled, test } from './fixtures';

test.beforeEach(async ({ page }) => {
  await page.goto('/');
  await settled(page);
});

test('heading, body and the published-app count', async ({ page }) => {
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('DevBox.ai');
  await expect(
    page.getByText('Find open-source apps, try them, and run your own copy. Free to use.'),
  ).toBeVisible();
  await expect(page.getByTestId('app-count')).toHaveText('30 published apps');
});

test('the search box opens /apps?q=…', async ({ page }) => {
  const search = page.getByRole('searchbox', { name: 'Search apps' });
  await expect(search).toHaveAttribute('placeholder', 'For example: analytics, wiki, git');
  await search.fill('wiki');
  await page.getByRole('button', { name: 'Search' }).click();
  await expect(page).toHaveURL('/apps?q=wiki');
  await expect(page.getByRole('link', { name: 'Wikibox' })).toBeVisible();
});

test('three steps with text statuses for M0', async ({ page }) => {
  const steps = page.locator('.step');
  await expect(steps).toHaveCount(3);
  await expect(steps.locator('h3')).toHaveText(['Find an app', 'Try a demo', 'Run your own copy']);
  await expect(steps.locator('.step-status')).toHaveText(['Available now', 'Planned', 'Planned']);
});

test('category tiles show counts and link to /categories/:id', async ({ page }) => {
  const section = page.getByRole('region', { name: 'Browse by category' });
  const tile = section.getByRole('link', { name: /Developer tools/ });
  await expect(tile).toContainText('24'); // gitbase + 23 tools; drafts and hidden apps not counted
  await expect(tile).toHaveAttribute('href', '/categories/dev-tools');
  await tile.click();
  await expect(page).toHaveURL('/apps?category=dev-tools');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Developer tools');
});

test('All categories goes to /categories', async ({ page }) => {
  await page.getByRole('link', { name: 'All categories' }).click();
  await expect(page).toHaveURL('/categories');
});

test('recently published shows the three newest apps and See all apps', async ({ page }) => {
  const section = page.getByRole('region', { name: 'Recently published' });
  await expect(section.locator('.app-name')).toHaveText(['Wikibox', 'Gitbase', 'Pulse Stats']);
  await expect(section.getByText('Community listing')).toHaveCount(3);
  await section.getByRole('link', { name: 'See all apps' }).click();
  await expect(page).toHaveURL('/apps');
});

test('provider panel links a visitor to the register form through sign-in', async ({ page }) => {
  await expect(page.getByRole('heading', { name: 'Maintain an open-source app?' })).toBeVisible();
  // Signed-in users get the form directly; E5 follows the whole trip.
  await expect(page.getByRole('link', { name: 'Register an app' })).toHaveAttribute(
    'href',
    '/api/v1/auth/github/login?next=%2Fprovider%2Fapps%2Fnew',
  );
});

test('empty catalog shows its message', async ({ page }) => {
  await page.route('**/api/v1/apps?*', (route) =>
    route.fulfill({ json: { items: [], total: 0, page: 1, page_size: 3 } }),
  );
  await page.reload();
  await settled(page);
  await expect(page.getByText('No apps have been published yet.')).toBeVisible();
  await expect(page.getByTestId('app-count')).toHaveText('0 published apps');
});
