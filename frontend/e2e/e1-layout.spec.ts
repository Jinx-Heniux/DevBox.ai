// E1 — Layout, CSP and accessibility smoke (FR-1, SEC-6, D-1, UX-1, UX-6, UX-7, UX-9).
import { expectAccessible, expectNoCspViolations, expect, settled, test } from './fixtures';

const ROUTES = [
  '/',
  '/categories',
  '/apps',
  '/apps?category=dev-tools&page=2',
  '/apps?q=nothing-matches-this',
  '/apps/wikibox',
  '/apps/no-such-app',
  '/no/such/page',
];

for (const path of ROUTES) {
  test(`${path} renders in the sidebar layout with no CSP or axe violations`, async ({
    page,
    cspViolations,
  }) => {
    await page.goto(path);
    await settled(page);
    await expect(page.getByRole('navigation', { name: 'Site' })).toBeVisible();
    await expect(page.getByRole('link', { name: 'Marketplace', exact: true })).toBeVisible();
    await expect(page.locator('h1')).toHaveCount(1);
    await expectAccessible(page);
    await expectNoCspViolations(cspViolations);
  });
}

test('the current page is marked in the sidebar by more than colour', async ({ page }) => {
  await page.goto('/categories');
  const current = page.getByRole('link', { name: 'Categories', exact: true }).first();
  await expect(current).toHaveAttribute('aria-current', 'page');
  await expect(current).toHaveCSS('font-weight', '600');
});

test('opening a select adds no CSP violations and stays accessible', async ({
  page,
  cspViolations,
}) => {
  await page.goto('/apps');
  await settled(page);
  await page.getByRole('combobox', { name: 'Category' }).click();
  await expect(page.getByRole('listbox')).toBeVisible();
  await expect(page.getByRole('option', { name: 'Developer tools' })).toBeVisible();
  await expectAccessible(page);
  await page.keyboard.press('Escape');
  await expect(page.getByRole('listbox')).toBeHidden();
  await expectNoCspViolations(cspViolations);
});

test('skip link is the first stop and moves focus to the content', async ({ page }) => {
  await page.goto('/apps');
  await settled(page);
  await page.keyboard.press('Tab');
  const skip = page.getByRole('link', { name: 'Skip to content' });
  await expect(skip).toBeFocused();
  await expect(skip).toBeInViewport();
  await page.keyboard.press('Enter');
  await expect(page.locator('#main')).toBeFocused();
});

test('keyboard alone reaches every control on the marketplace', async ({ page }) => {
  await page.goto('/apps?tag=go');
  await settled(page);
  const focusable = await page.$$eval(
    'a[href], button, input, [tabindex="0"], [role="combobox"]',
    (els) =>
      els
        .filter(
          (el) => (el as HTMLElement).offsetParent !== null && !el.closest('[aria-hidden="true"]'),
        )
        .map((el, i) => {
          (el as HTMLElement).dataset.kbd = String(i);
          return String(i);
        }),
  );
  const reached = new Set<string>();
  for (let i = 0; i < focusable.length + 10; i++) {
    await page.keyboard.press('Tab');
    const id = await page.evaluate(() => {
      const el = document.activeElement as HTMLElement | null;
      return el?.closest<HTMLElement>('[data-kbd]')?.dataset.kbd ?? null;
    });
    if (id !== null) reached.add(id);
  }
  expect(focusable.filter((id) => !reached.has(id))).toEqual([]);
});

test('a visible focus ring is drawn on focused controls (UX-6)', async ({ page }) => {
  await page.goto('/apps');
  await settled(page);
  await page.keyboard.press('Tab');
  await page.keyboard.press('Tab'); // first link after the skip link
  const outline = await page.evaluate(() => {
    const s = getComputedStyle(document.activeElement as Element);
    return { style: s.outlineStyle, width: s.outlineWidth, offset: s.outlineOffset };
  });
  expect(outline).toEqual({ style: 'solid', width: '2px', offset: '2px' });
});

for (const path of ['/', '/categories', '/apps', '/apps/wikibox']) {
  test(`${path} has no horizontal scroll at 360 px`, async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 });
    await page.goto(path);
    await settled(page);
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
    );
    expect(overflow).toBeLessThanOrEqual(0);
  });
}

test('below 768 px the sidebar is a top bar with a menu button', async ({ page }) => {
  await page.setViewportSize({ width: 767, height: 900 });
  await page.goto('/');
  const menu = page.getByRole('button', { name: 'Menu' });
  const nav = page.getByRole('navigation', { name: 'Site' });
  await expect(menu).toBeVisible();
  await expect(menu).toHaveAttribute('aria-expanded', 'false');
  await expect(nav).toBeHidden();
  await menu.click();
  await expect(menu).toHaveAttribute('aria-expanded', 'true');
  await expect(nav).toBeVisible();
  await nav.getByRole('link', { name: 'Categories' }).click();
  await expect(page).toHaveURL('/categories');
  await expect(nav).toBeHidden();
  await expectAccessible(page);
});

test('at 768 px and wider the menu button is not shown', async ({ page }) => {
  await page.setViewportSize({ width: 768, height: 900 });
  await page.goto('/');
  await expect(page.getByRole('button', { name: 'Menu' })).toBeHidden();
  await expect(page.getByRole('navigation', { name: 'Site' })).toBeVisible();
});

test('reduced motion removes transitions and animations (UX-9)', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/apps');
  await settled(page);
  const moving = await page.evaluate(
    () =>
      [...document.querySelectorAll('*')].filter((el) => {
        const s = getComputedStyle(el);
        const durations = [...s.transitionDuration.split(','), ...s.animationDuration.split(',')];
        return durations.some((d) => parseFloat(d) > 0);
      }).length,
  );
  expect(moving).toBe(0);
});

test('fonts load from the portal itself, nothing from third parties (PRIV-4)', async ({ page }) => {
  const hosts = new Set<string>();
  page.on('request', (r) => hosts.add(new URL(r.url()).host));
  await page.goto('/apps/wikibox');
  await settled(page);
  await page.evaluate(() => document.fonts.ready);
  expect([...hosts]).toEqual(['127.0.0.1:8001']);
});
