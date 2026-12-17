// E3 — Browse (FR-2 – FR-5, FR-18, FR-22, UX-2, UX-11). Seed data: backend/scripts/e2e_db.py.
import { expect, settled, test } from './fixtures';

const HIDDEN = ['Secret Draft', 'Old Unpublished', 'Removed App'];

test('lists published apps only, newest first, 24 per page', async ({ page }) => {
  await page.goto('/apps');
  await settled(page);
  await expect(page.getByRole('status')).toHaveText('30 apps');
  const names = page.locator('.app-name');
  await expect(names).toHaveCount(24);
  await expect(names.first()).toHaveText('Wikibox');
  for (const name of HIDDEN) await expect(page.getByText(name)).toHaveCount(0);
});

test('cards show summary, category, tags, provider and the listing badge', async ({ page }) => {
  await page.goto('/apps?q=wikibox');
  await settled(page);
  const card = page.locator('.app-card').first();
  await expect(card.locator('.app-name')).toHaveText('Wikibox');
  await expect(card).toContainText('A wiki for small teams.');
  await expect(card).toContainText('Content and media');
  await expect(card.locator('.tags')).toHaveText(/python\s*postgres/);
  await expect(card).toContainText('by @ana');
  await expect(card.locator('.badge')).toHaveText('Community listing');
});

test('search, filter by category and tag, sort, and paginate — all in the URL', async ({
  page,
}) => {
  await page.goto('/apps');
  await settled(page);

  await page.getByRole('searchbox', { name: 'Search apps' }).fill('git');
  await page.getByRole('button', { name: 'Search' }).click();
  await expect(page).toHaveURL('/apps?q=git');
  await expect(page.locator('.app-name')).toHaveText(['Gitbase']);

  await page.goto('/apps');
  await page.getByRole('combobox', { name: 'Category' }).click();
  await page.getByRole('option', { name: 'Developer tools' }).click();
  await expect(page).toHaveURL('/apps?category=dev-tools');
  await expect(page.getByRole('status')).toHaveText('24 apps');

  await page
    .locator('.app-card', { hasText: 'Gitbase' })
    .getByRole('link', { name: 'sqlite' })
    .click();
  await expect(page).toHaveURL('/apps?tag=sqlite');
  await expect(page.locator('.app-name')).toHaveText(['Gitbase', 'Uptime Owl']);

  // Category and tag combine with AND (FR-3).
  await page.goto('/apps?category=dev-tools&tag=sqlite');
  await settled(page);
  await expect(page.locator('.app-name')).toHaveText(['Gitbase']);

  await page.goto('/apps?category=dev-tools');
  await settled(page);
  await page.getByRole('combobox', { name: 'Sort by' }).click();
  await page.getByRole('option', { name: 'Name' }).click();
  await expect(page).toHaveURL('/apps?category=dev-tools&sort=name');
  await expect(page.locator('.app-name').first()).toHaveText('Gitbase');

  await page.goto('/apps');
  await settled(page);
  await page.getByRole('navigation', { name: 'Pages' }).getByRole('link', { name: 'Next' }).click();
  await expect(page).toHaveURL('/apps?page=2');
  await expect(page.locator('.app-name')).toHaveCount(6);
  await expect(
    page.getByRole('navigation', { name: 'Pages' }).getByRole('link', { name: 'Page 2' }),
  ).toHaveAttribute('aria-current', 'page');
});

test('removing a tag filter chip clears it', async ({ page }) => {
  await page.goto('/apps?tag=sqlite');
  await settled(page);
  await page.getByRole('button', { name: 'Remove tag filter sqlite' }).click();
  await expect(page).toHaveURL('/apps');
});

test('reload and back/forward restore the view (UX-2)', async ({ page }) => {
  await page.goto('/apps?category=dev-tools&sort=name&page=1');
  await settled(page);
  await expect(page.getByRole('combobox', { name: 'Category' })).toHaveText('Developer tools');
  await expect(page.getByRole('combobox', { name: 'Sort by' })).toHaveText('Name');

  await page.goto('/apps?q=owl');
  await settled(page);
  await page.goto('/apps?tag=rust');
  await settled(page);
  await expect(page.locator('.app-name')).toHaveText(['Vaultkeep']);

  await page.goBack();
  await settled(page);
  await expect(page).toHaveURL('/apps?q=owl');
  await expect(page.getByRole('searchbox', { name: 'Search apps' })).toHaveValue('owl');
  await expect(page.locator('.app-name')).toHaveText(['Uptime Owl']);

  await page.goForward();
  await settled(page);
  await expect(page.locator('.app-name')).toHaveText(['Vaultkeep']);

  await page.reload();
  await settled(page);
  await expect(page.locator('.app-name')).toHaveText(['Vaultkeep']);
});

test('an empty result offers Clear filters', async ({ page }) => {
  await page.goto('/apps?q=nothing-matches-this');
  await settled(page);
  await expect(page.getByText('No apps match these filters.')).toBeVisible();
  await page.getByRole('link', { name: 'Clear filters' }).click();
  await expect(page).toHaveURL('/apps');
  await expect(page.getByRole('status')).toHaveText('30 apps');
});

test('categories page lists every category with counts (FR-22)', async ({ page }) => {
  await page.goto('/categories');
  await settled(page);
  const items = page.locator('.category-item');
  await expect(items).toHaveCount(8);
  await expect(items.first()).toContainText('Developer tools');
  await expect(items.first()).toContainText('24 apps');
  await expect(page.locator('.category-item', { hasText: 'Security and identity' })).toContainText(
    '1 app',
  );
  await items.first().click();
  await expect(page).toHaveURL('/apps?category=dev-tools');
});

test('detail page shows licence, links in a new tab and the community notice', async ({ page }) => {
  await page.goto('/apps/wikibox');
  await settled(page);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Wikibox');
  await expect(page).toHaveTitle('Wikibox · DevBox.ai');
  await expect(
    page.getByText('Community listing. Added by @ana, who has not shown they maintain this app.'),
  ).toBeVisible();

  const facts = page.getByRole('complementary', { name: 'About this app' });
  const licence = facts.getByRole('link', { name: /MIT/ });
  await expect(licence).toHaveAttribute('href', 'https://spdx.org/licenses/MIT.html');
  for (const [name, href] of [
    [/Source repository/, 'https://example.org/wikibox'],
    [/Homepage/, 'https://example.org/wikibox'],
  ] as const) {
    const link = facts.getByRole('link', { name });
    await expect(link).toHaveAttribute('href', href);
    await expect(link).toHaveAttribute('target', '_blank');
    await expect(link).toHaveAttribute('rel', 'noopener noreferrer');
    await expect(link).toContainText('(opens in a new tab)');
  }
  await expect(facts).toContainText('Content and media');
  await expect(facts).toContainText('Last updated');
});

test('detail Markdown renders allowed elements and neutralises the rest (SEC-7)', async ({
  page,
}) => {
  await page.goto('/apps/wikibox');
  await settled(page);
  const md = page.locator('.markdown');
  await expect(md.locator('h2', { hasText: 'What it does' })).toBeVisible();
  await expect(md.locator('h3', { hasText: 'Features' })).toBeVisible();
  await expect(md.locator('table')).toBeVisible();
  await expect(md.locator('pre code')).toHaveText('docker compose up -d\n');
  await expect(md.locator('h1')).toHaveCount(0); // "# A top-level heading" is clamped to h2
  await expect(md.locator('script, img, iframe, style')).toHaveCount(0);
  await expect(md.getByText('<script>window.__xss = 1</script>')).toBeVisible();
  await expect(md.getByRole('link', { name: 'click me' })).toHaveCount(0);
  await expect(md.getByRole('link', { name: /diagram/ })).toHaveAttribute(
    'href',
    'https://example.org/diagram.png',
  );
  await expect(md.getByRole('link', { name: 'write to us' })).toHaveAttribute(
    'href',
    'mailto:team@example.org',
  );
  expect(await page.evaluate(() => window.__xss)).toBeUndefined();
});

for (const slug of ['secret-draft', 'old-unpublished', 'removed-app', 'no-such-app']) {
  test(`/apps/${slug} shows Not found to a visitor (FR-5)`, async ({ page }) => {
    await page.goto(`/apps/${slug}`);
    await settled(page);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('App not found');
    await expect(page.getByText(`There is no app called ${slug}.`)).toBeVisible();
    await page.getByRole('link', { name: 'Back to marketplace' }).click();
    await expect(page).toHaveURL('/apps');
  });
}

test('unknown pages show Not found', async ({ page }) => {
  await page.goto('/no/such/page');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Page not found');
});
