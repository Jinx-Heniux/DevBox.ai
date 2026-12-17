// Shared e2e fixtures: every page is checked for CSP violations (E1, SEC-6, D-1) and for axe
// serious or critical violations in light and dark themes (UX-1).
import AxeBuilder from '@axe-core/playwright';
import { test as base, expect, type Page } from '@playwright/test';

interface CspViolation {
  directive: string;
  blocked: string;
  sample: string;
}

declare global {
  interface Window {
    __cspViolations: CspViolation[];
    __xss?: unknown;
  }
}

export const test = base.extend<{ cspViolations: () => Promise<CspViolation[]> }>({
  cspViolations: async ({ page }, use) => {
    await page.addInitScript(() => {
      window.__cspViolations = [];
      document.addEventListener('securitypolicyviolation', (e) => {
        window.__cspViolations.push({
          directive: e.violatedDirective,
          blocked: e.blockedURI,
          sample: e.sample,
        });
      });
    });
    const consoleCsp: string[] = [];
    page.on('console', (msg) => {
      if (msg.text().includes('Content Security Policy')) consoleCsp.push(msg.text());
    });
    await use(async () => [
      ...(await page.evaluate(() => window.__cspViolations ?? [])),
      ...consoleCsp.map((text) => ({ directive: 'console', blocked: '', sample: text })),
    ]);
  },
});

export { expect };

/** Fails on any CSP violation recorded since the page was opened. */
export async function expectNoCspViolations(
  violations: () => Promise<CspViolation[]>,
): Promise<void> {
  expect(await violations()).toEqual([]);
}

/** UX-1: no serious or critical axe violations, in light and in dark theme. */
export async function expectAccessible(page: Page): Promise<void> {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme });
    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
      .analyze();
    const serious = results.violations
      .filter((v) => v.impact === 'serious' || v.impact === 'critical')
      .map((v) => ({
        theme: colorScheme,
        id: v.id,
        help: v.help,
        nodes: v.nodes.map((n) => n.target.join(' ')),
      }));
    expect(serious).toEqual([]);
  }
  await page.emulateMedia({ colorScheme: 'light' });
}

/** Waits until the page's data has loaded (no busy regions left). */
export async function settled(page: Page): Promise<void> {
  await expect(page.locator('[aria-busy="true"]')).toHaveCount(0);
}
