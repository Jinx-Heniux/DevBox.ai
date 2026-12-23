// Sidebar layout (FR-1, UX-7) and router behaviour: titles, focus on page change (UX-6) and
// scroll restoration.
import { flushPromises } from '@vue/test-utils';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { RouteLocationNormalized } from 'vue-router';

import App from '@/App.vue';
import { router } from '@/router';

import { CATEGORIES, mountAt, stubApi } from './helpers';

afterEach(() => {
  vi.unstubAllGlobals();
  document.body.replaceChildren();
});

function stubCatalog() {
  stubApi({
    '/api/v1/categories': () => Response.json(CATEGORIES),
    '/api/v1/apps': () => Response.json({ items: [], total: 0, page: 1, page_size: 24 }),
  });
}

describe('App shell (FR-1, UX-7)', () => {
  it('offers a skip link to the main content and the Browse navigation', async () => {
    stubCatalog();
    const { wrapper } = await mountAt('/categories', App);
    expect(wrapper.find('a.skip-link').attributes('href')).toBe('#main');
    expect(wrapper.find('main#main').exists()).toBe(true);
    const nav = wrapper.find('nav[aria-label="Site"]');
    expect(nav.findAll('a').map((a) => a.text())).toEqual(['Home', 'Marketplace', 'Categories']);
  });

  it('marks only the current section, counting app detail as Marketplace', async () => {
    stubCatalog();
    const { wrapper, router: memory } = await mountAt('/categories', App);
    const current = () =>
      wrapper.findAll('nav[aria-label="Site"] a[aria-current="page"]').map((a) => a.text());
    expect(current()).toEqual(['Categories']);
    await memory.push('/apps/wiki');
    await flushPromises();
    expect(current()).toEqual(['Marketplace']);
  });

  it('the menu button opens and closes the menu, and navigating closes it', async () => {
    stubCatalog();
    const { wrapper, router: memory } = await mountAt('/', App);
    const button = wrapper.find('button[aria-controls="site-nav"]');
    expect(button.attributes('aria-expanded')).toBe('false');
    await button.trigger('click');
    expect(button.attributes('aria-expanded')).toBe('true');
    expect(wrapper.find('.sidebar').classes()).toContain('menu-open');
    await memory.push('/categories');
    await flushPromises();
    expect(button.attributes('aria-expanded')).toBe('false');
  });
});

describe('Router', () => {
  const at = (path: string, matched = 1) =>
    ({ path, matched: Array(matched).fill({}) }) as unknown as RouteLocationNormalized;

  it('restores the saved position on back/forward', () => {
    const scroll = router.options.scrollBehavior;
    expect(scroll?.(at('/a'), at('/b'), { left: 0, top: 120 })).toEqual({ left: 0, top: 120 });
  });

  it('scrolls to the top on a new page and stays put on a query-only change', () => {
    const scroll = router.options.scrollBehavior;
    expect(scroll?.(at('/apps'), at('/'), null)).toEqual({ top: 0 });
    expect(scroll?.(at('/apps'), at('/apps'), null)).toBe(false);
  });

  it('sets the page title and moves focus to the main area on a page change', async () => {
    stubCatalog();
    vi.stubGlobal('requestAnimationFrame', (run: FrameRequestCallback) => run(0));
    const main = document.createElement('main');
    main.id = 'main';
    main.tabIndex = -1;
    document.body.append(main);

    await router.push('/');
    expect(document.title).toBe('DevBox.ai');
    await router.push('/categories');
    expect(document.title).toBe('Categories · DevBox.ai');
    expect(document.activeElement).toBe(main);
  });

  it('keeps focus where it is on a query-only change', async () => {
    stubCatalog();
    const raf = vi.fn();
    vi.stubGlobal('requestAnimationFrame', raf);
    await router.push('/apps');
    raf.mockClear();
    await router.push('/apps?sort=name');
    expect(raf).not.toHaveBeenCalled();
  });
});
