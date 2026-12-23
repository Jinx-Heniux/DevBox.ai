// Catalog pages: categories (FR-22), marketplace (FR-2 – FR-4, UX-2, UX-3), app detail (FR-5,
// FR-18) and not found.
import { flushPromises, type VueWrapper } from '@vue/test-utils';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { CATEGORIES, appDetail, appSummary, mountAt, stubApi } from './helpers';

afterEach(() => {
  vi.unstubAllGlobals();
  document.body.replaceChildren();
});

const fail = () => Response.json({ detail: 'boom' }, { status: 500 });
const categories = () => Response.json(CATEGORIES);

function appPage(items: unknown[], total = items.length, page = 1) {
  return () => Response.json({ items, total, page, page_size: 24 });
}

function buttonNamed(wrapper: VueWrapper, name: string) {
  const button = wrapper.findAll('button').find((b) => b.text() === name);
  if (!button) throw new Error(`no button named ${name}`);
  return button;
}

describe('Categories page (FR-22)', () => {
  it('lists every category with its blurb, app count and link', async () => {
    stubApi({ '/api/v1/categories': categories });
    const { wrapper } = await mountAt('/categories');
    const items = wrapper.findAll('.category-item');
    expect(items.map((i) => i.attributes('href'))).toEqual([
      '/categories/dev-tools',
      '/categories/data',
    ]);
    expect(items[0]?.text()).toContain('Build and ship');
    expect(items[0]?.text()).toContain('2 apps');
    expect(items[1]?.text()).toContain('1 app');
  });

  it('says so when there are no categories', async () => {
    stubApi({ '/api/v1/categories': () => Response.json([]) });
    const { wrapper } = await mountAt('/categories');
    expect(wrapper.text()).toContain('There are no categories yet.');
  });

  it('shows an error and loads again on Try again', async () => {
    let calls = 0;
    stubApi({
      '/api/v1/categories': () => (++calls === 1 ? fail() : categories()),
    });
    const { wrapper } = await mountAt('/categories');
    expect(wrapper.text()).toContain('Could not load categories.');
    await buttonNamed(wrapper, 'Try again').trigger('click');
    await flushPromises();
    expect(wrapper.findAll('.category-item')).toHaveLength(2);
  });

  it('a category link redirects to the filtered marketplace', async () => {
    stubApi({ '/api/v1/categories': categories, '/api/v1/apps': appPage([]) });
    const { router } = await mountAt('/categories/data');
    expect(router.currentRoute.value.fullPath).toBe('/apps?category=data');
  });
});

describe('Marketplace page (FR-2 – FR-4, UX-2)', () => {
  it('sends the query-string state to the API and shows the results', async () => {
    const seen = stubApi({
      '/api/v1/categories': categories,
      '/api/v1/apps': appPage([appSummary('wiki'), appSummary('git')], 2),
    });
    const { wrapper } = await mountAt('/apps?q=wi&category=data&tag=go&sort=name');
    expect(seen).toContain('/api/v1/apps?q=wi&category=data&tag=go&sort=name&page=1&page_size=24');
    expect(wrapper.find('h1').text()).toBe('Data and analytics');
    expect(document.title).toBe('Data and analytics · DevBox.ai');
    expect(wrapper.find('[role="status"]').text()).toBe('2 apps');
    expect(wrapper.findAll('.app-card')).toHaveLength(2);
    expect(wrapper.find<HTMLInputElement>('#market-q').element.value).toBe('wi');
  });

  it('is titled Marketplace without a category, and counts one app in the singular', async () => {
    stubApi({ '/api/v1/categories': categories, '/api/v1/apps': appPage([appSummary('a')]) });
    const { wrapper } = await mountAt('/apps');
    expect(wrapper.find('h1').text()).toBe('Marketplace');
    expect(wrapper.find('[role="status"]').text()).toBe('1 app');
  });

  it('search trims the text and starts again at page 1', async () => {
    stubApi({ '/api/v1/categories': categories, '/api/v1/apps': appPage([], 0, 3) });
    const { wrapper, router } = await mountAt('/apps?page=3&tag=go');
    await wrapper.find('#market-q').setValue('  wiki ');
    await wrapper.find('form').trigger('submit');
    await flushPromises();
    expect(router.currentRoute.value.fullPath).toBe('/apps?q=wiki&tag=go');
  });

  it('removes a tag filter from its chip', async () => {
    stubApi({ '/api/v1/categories': categories, '/api/v1/apps': appPage([]) });
    const { wrapper, router } = await mountAt('/apps?tag=go&tag=rust');
    expect(wrapper.find('.active-tags').text()).toContain('go');
    await buttonNamed(wrapper, 'goRemove tag filter go').trigger('click');
    await flushPromises();
    expect(router.currentRoute.value.fullPath).toBe('/apps?tag=rust');
  });

  it('pages through results with Previous, numbered pages and Next', async () => {
    const items = Array.from({ length: 24 }, (_, i) => appSummary(`app-${i}`));
    stubApi({ '/api/v1/categories': categories, '/api/v1/apps': appPage(items, 100, 2) });
    const { wrapper } = await mountAt('/apps?page=2');
    const links = wrapper.findAll('.pagination a');
    expect(links.map((l) => l.text())).toEqual([
      'Previous',
      'Page 1',
      'Page 2',
      'Page 3',
      'Page 4',
      'Page 5',
      'Next',
    ]);
    // Only the current page is marked current, not Previous or Next (which share its path).
    expect(
      links.filter((l) => l.attributes('aria-current') === 'page').map((l) => l.text()),
    ).toEqual(['Page 2']);
    expect(links[0]?.attributes('href')).toBe('/apps');
    expect(links.at(-1)?.attributes('href')).toBe('/apps?page=3');
  });

  it('reloads when the query string changes', async () => {
    const seen = stubApi({ '/api/v1/categories': categories, '/api/v1/apps': appPage([]) });
    const { router } = await mountAt('/apps');
    await router.push('/apps?sort=name');
    await flushPromises();
    expect(seen.filter((s) => s.startsWith('/api/v1/apps'))).toEqual([
      '/api/v1/apps?sort=newest&page=1&page_size=24',
      '/api/v1/apps?sort=name&page=1&page_size=24',
    ]);
  });

  it('distinguishes an empty catalog from filters that match nothing', async () => {
    stubApi({ '/api/v1/categories': categories, '/api/v1/apps': appPage([]) });
    const filtered = await mountAt('/apps?q=zzz');
    expect(filtered.wrapper.text()).toContain('No apps match these filters.');
    filtered.wrapper.unmount();

    const empty = await mountAt('/apps');
    expect(empty.wrapper.text()).not.toContain('No apps match these filters.');
  });

  it('shows an error with Try again when apps fail to load', async () => {
    stubApi({ '/api/v1/categories': categories, '/api/v1/apps': fail });
    const { wrapper } = await mountAt('/apps');
    expect(wrapper.text()).toContain('Could not load apps.');
    expect(buttonNamed(wrapper, 'Try again').exists()).toBe(true);
  });
});

describe('App detail page (FR-5, FR-18)', () => {
  it('shows the app, its rendered description and its facts', async () => {
    const seen = stubApi({ '/api/v1/apps/wiki': () => Response.json(appDetail('wiki')) });
    const { wrapper } = await mountAt('/apps/wiki');
    expect(seen).toEqual(['/api/v1/apps/wiki']);
    expect(wrapper.find('h1').text()).toBe('WIKI');
    expect(document.title).toBe('WIKI · DevBox.ai');
    expect(wrapper.find('.detail-main strong').text()).toBe('useful');
    const facts = wrapper.find('.detail-facts');
    expect(facts.find('a[href="/categories/dev-tools"]').text()).toBe('Developer tools');
    expect(facts.find('a[href="/apps?tag=go"]').text()).toBe('go');
    expect(facts.find('a[href="https://spdx.org/licenses/MIT.html"]').exists()).toBe(true);
    expect(facts.find('a[href="https://github.com/ana/wiki"]').exists()).toBe(true);
    expect(facts.find('a[href="https://wiki.example.org/"]').exists()).toBe(true);
    expect(facts.text()).toContain('@ana');
    expect(facts.text()).toContain('Published');
  });

  it('warns that a community listing is not verified, naming who added it', async () => {
    stubApi({ '/api/v1/apps/wiki': () => Response.json(appDetail('wiki')) });
    const { wrapper } = await mountAt('/apps/wiki');
    expect(wrapper.find('.notice').text()).toContain(
      'Added by @ana, who has not shown they maintain this app.',
    );
  });

  it('leaves out optional facts and says when there is no description', async () => {
    const bare = appDetail('wiki', {
      description: '',
      tags: [],
      homepage_url: null,
      provider_handle: null,
      published_at: null,
      listing_kind: 'maintainer_verified',
    });
    stubApi({ '/api/v1/apps/wiki': () => Response.json(bare) });
    const { wrapper } = await mountAt('/apps/wiki');
    expect(wrapper.text()).toContain('The provider has not added a description.');
    const facts = wrapper.find('.detail-facts').text();
    for (const label of ['Tech tags', 'Homepage', 'Listed by', 'Published']) {
      expect(facts).not.toContain(label);
    }
    expect(wrapper.find('.notice').exists()).toBe(false);
  });

  it('says the app is not found on a 404', async () => {
    stubApi({});
    const { wrapper } = await mountAt('/apps/missing');
    expect(wrapper.find('h1').text()).toBe('App not found');
    expect(wrapper.text()).toContain('There is no app called missing.');
    expect(document.title).toBe('App not found · DevBox.ai');
  });

  it('shows an error with Try again on other failures', async () => {
    stubApi({ '/api/v1/apps/wiki': fail });
    const { wrapper } = await mountAt('/apps/wiki');
    expect(wrapper.text()).toContain('Could not load this app.');
    expect(buttonNamed(wrapper, 'Try again').exists()).toBe(true);
  });

  it('loads the new app when the slug changes', async () => {
    stubApi({
      '/api/v1/apps/wiki': () => Response.json(appDetail('wiki')),
      '/api/v1/apps/git': () => Response.json(appDetail('git')),
    });
    const { wrapper, router } = await mountAt('/apps/wiki');
    await router.push('/apps/git');
    await flushPromises();
    expect(wrapper.find('h1').text()).toBe('GIT');
  });
});

describe('Not found page', () => {
  it('is shown for an unknown address and links back to the marketplace', async () => {
    stubApi({});
    const { wrapper } = await mountAt('/no/such/page');
    expect(wrapper.find('h1').text()).toBe('Page not found');
    expect(wrapper.find('a[href="/apps"]').text()).toBe('Back to marketplace');
  });
});
