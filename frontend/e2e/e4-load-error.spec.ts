// E4 — Load error (UX-3): an API failure shows "Could not load apps." and Try again recovers.
import { expect, settled, test } from './fixtures';

test('Try again recovers after a failed load', async ({ page }) => {
  let fail = true;
  await page.route('**/api/v1/apps?*', (route) =>
    fail ? route.fulfill({ status: 503, json: { detail: 'Unavailable' } }) : route.fallback(),
  );
  await page.goto('/apps');
  const alert = page.getByRole('alert');
  await expect(alert).toContainText('Could not load apps.');
  fail = false;
  await alert.getByRole('button', { name: 'Try again' }).click();
  await settled(page);
  await expect(page.getByRole('alert')).toHaveCount(0);
  await expect(page.getByRole('status')).toHaveText('30 apps');
});

test('a network failure shows the same error', async ({ page }) => {
  await page.route('**/api/v1/apps?*', (route) => route.abort('failed'));
  await page.goto('/apps');
  await expect(page.getByRole('alert')).toContainText('Could not load apps.');
});

test('a slow response shows a skeleton, a fast one does not flash it', async ({ page }) => {
  await page.route('**/api/v1/apps?*', async (route) => {
    await new Promise((r) => setTimeout(r, 1200));
    await route.fallback();
  });
  await page.goto('/apps');
  await expect(page.getByTestId('skeleton')).toBeVisible();
  await settled(page);
  await expect(page.getByTestId('skeleton')).toHaveCount(0);

  await page.unrouteAll();
  const shown: boolean[] = [];
  await page.exposeFunction('reportSkeleton', (v: boolean) => shown.push(v));
  await page.addInitScript(() => {
    new MutationObserver(() => {
      if (document.querySelector('[data-testid="skeleton"]'))
        (window as unknown as { reportSkeleton: (v: boolean) => void }).reportSkeleton(true);
    }).observe(document, { childList: true, subtree: true });
  });
  await page.goto('/apps');
  await settled(page);
  expect(shown).toEqual([]);
});

test('detail load failure offers Try again', async ({ page }) => {
  let fail = true;
  await page.route('**/api/v1/apps/wikibox', (route) =>
    fail ? route.fulfill({ status: 500, json: { detail: 'x' } }) : route.fallback(),
  );
  await page.goto('/apps/wikibox');
  await expect(page.getByRole('alert')).toContainText('Could not load this app.');
  fail = false;
  await page.getByRole('button', { name: 'Try again' }).click();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Wikibox');
});
