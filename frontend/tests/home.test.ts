// FR-21: Home steps follow the milestone; app count from `total`; empty-catalog message.
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia } from 'pinia';
import PrimeVue from 'primevue/config';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { createMemoryHistory, createRouter } from 'vue-router';

import { homeSteps } from '@/config/milestone';
import HomePage from '@/pages/HomePage.vue';
import { primeVueConfig } from '@/primevue';
import { routes } from '@/router';

const CATEGORIES = [
  { id: 'dev-tools', title: 'Developer tools', blurb: 'b', app_count: 2 },
  { id: 'data', title: 'Data and analytics', blurb: 'b', app_count: 0 },
];

function app(slug: string) {
  return {
    slug,
    name: slug.toUpperCase(),
    summary: 's',
    category: { id: 'dev-tools', title: 'Developer tools' },
    tags: ['go'],
    provider_handle: 'ana',
    listing_kind: 'community',
    published_at: '2026-12-10T00:00:00Z',
  };
}

function stubApi(apps: { items: unknown[]; total: number } | 'fail') {
  const seen: string[] = [];
  vi.stubGlobal(
    'fetch',
    vi.fn(async (request: Request) => {
      const url = new URL(request.url);
      seen.push(url.pathname + url.search);
      if (url.pathname === '/api/v1/categories') return Response.json(CATEGORIES);
      if (url.pathname === '/api/v1/apps') {
        if (apps === 'fail') return new Response('{}', { status: 500 });
        return Response.json({ ...apps, page: 1, page_size: 3 });
      }
      return new Response('{}', { status: 404 });
    }),
  );
  return seen;
}

async function mountHome() {
  const router = createRouter({ history: createMemoryHistory(), routes });
  await router.push('/');
  const wrapper = mount(HomePage, {
    global: { plugins: [router, createPinia(), [PrimeVue, primeVueConfig]] },
  });
  await flushPromises();
  return { wrapper, router };
}

afterEach(() => vi.unstubAllGlobals());

describe('Home steps (FR-21)', () => {
  it('M0: find available, demo and own copy planned, own copy names cloud', () => {
    const steps = homeSteps(0);
    expect(steps.map((s) => s.status)).toEqual(['Available now', 'Planned', 'Planned']);
    expect(steps[2]?.body).toContain('or deploy to your own cloud account');
  });

  it('M1: own copy available, cloud deployment planned', () => {
    const steps = homeSteps(1);
    expect(steps.map((s) => s.status)).toEqual(['Available now', 'Planned', 'Available now']);
    expect(steps[2]?.body).toContain('Deploying to your own cloud account is planned.');
  });

  it('M2: demos available', () => {
    expect(homeSteps(2).map((s) => s.status)).toEqual([
      'Available now',
      'Available now',
      'Available now',
    ]);
    expect(homeSteps(2)[2]?.body).toContain('is planned');
  });

  it('M3: cloud deployment no longer planned', () => {
    expect(homeSteps(3)[2]?.body).toBe(
      'Download a bundle for your own machine, or deploy to your own cloud account. You keep full control.',
    );
  });
});

describe('Home page (FR-21)', () => {
  it('shows the app count from total, the categories and three recent apps', async () => {
    const seen = stubApi({ items: [app('a'), app('b'), app('c')], total: 168 });
    const { wrapper } = await mountHome();
    expect(wrapper.find('[data-testid="app-count"]').text()).toBe('168 published apps');
    expect(seen).toContain('/api/v1/apps?page_size=3&sort=newest');
    expect(wrapper.findAll('.cat').map((c) => c.attributes('href'))).toEqual([
      '/categories/dev-tools',
      '/categories/data',
    ]);
    expect(wrapper.findAll('.app-card')).toHaveLength(3);
    expect(wrapper.findAll('.step-status').map((s) => s.text())).toEqual(
      homeSteps().map((s) => s.status),
    );
    expect(wrapper.text()).toContain('Maintain an open-source app?');
    expect(wrapper.find('a[href="/provider/apps/new"]').text()).toBe('Register an app');
  });

  it('says "1 published app" in the singular', async () => {
    stubApi({ items: [app('a')], total: 1 });
    const { wrapper } = await mountHome();
    expect(wrapper.find('[data-testid="app-count"]').text()).toBe('1 published app');
  });

  it('shows the empty-catalog message', async () => {
    stubApi({ items: [], total: 0 });
    const { wrapper } = await mountHome();
    expect(wrapper.text()).toContain('No apps have been published yet.');
    expect(wrapper.find('[data-testid="app-count"]').text()).toBe('0 published apps');
  });

  it('shows an error with Try again when apps fail to load', async () => {
    stubApi('fail');
    const { wrapper } = await mountHome();
    expect(wrapper.text()).toContain('Could not load apps.');
    expect(wrapper.findAll('button').some((b) => b.text() === 'Try again')).toBe(true);
  });

  it('search opens /apps?q=…', async () => {
    stubApi({ items: [], total: 0 });
    const { wrapper, router } = await mountHome();
    await wrapper.find('#home-q').setValue('  wiki ');
    await wrapper.find('form').trigger('submit');
    await vi.waitFor(() => expect(router.currentRoute.value.fullPath).toBe('/apps?q=wiki'));
  });
});
