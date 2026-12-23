// Shared set-up for page tests: a fake backend behind fetch, and a page mounted with the real
// routes, Pinia and PrimeVue.
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia } from 'pinia';
import PrimeVue from 'primevue/config';
import { vi } from 'vitest';
import type { Component } from 'vue';
import { createMemoryHistory, createRouter, RouterView } from 'vue-router';

import type { AppDetail, AppSummary, Category } from '@/api/client';
import { primeVueConfig } from '@/primevue';
import { routes } from '@/router';

export const CATEGORIES: Category[] = [
  { id: 'dev-tools', title: 'Developer tools', blurb: 'Build and ship', app_count: 2 },
  { id: 'data', title: 'Data and analytics', blurb: 'Numbers', app_count: 1 },
];

export function appSummary(slug: string, overrides: Partial<AppSummary> = {}): AppSummary {
  return {
    slug,
    name: slug.toUpperCase(),
    summary: `${slug} summary`,
    category: { id: 'dev-tools', title: 'Developer tools' },
    tags: ['go'],
    provider_handle: 'ana',
    listing_kind: 'community',
    published_at: '2026-12-10T00:00:00Z',
    ...overrides,
  };
}

export function appDetail(slug: string, overrides: Partial<AppDetail> = {}): AppDetail {
  return {
    ...appSummary(slug),
    description: '## About\n\nA **useful** tool.',
    license: 'MIT',
    repo_url: `https://github.com/ana/${slug}`,
    homepage_url: `https://${slug}.example.org/`,
    status: 'published',
    takedown_reason: null,
    updated_at: '2026-12-12T00:00:00Z',
    ...overrides,
  };
}

/** Maps a request path to a response. Unmatched paths return 404. */
export type Routes = Record<string, () => Response>;

/** Replaces fetch with a fake backend and returns every path + query it was asked for. */
export function stubApi(responses: Routes): string[] {
  const seen: string[] = [];
  vi.stubGlobal(
    'fetch',
    vi.fn(async (request: Request) => {
      const url = new URL(request.url);
      seen.push(url.pathname + url.search);
      const respond = responses[url.pathname];
      return respond ? respond() : Response.json({ detail: 'Not found' }, { status: 404 });
    }),
  );
  return seen;
}

/** jsdom has no matchMedia; PrimeVue's Select asks it for the viewport size. */
function stubMatchMedia(): void {
  vi.stubGlobal(
    'matchMedia',
    vi.fn((query: string) => ({
      matches: false,
      media: query,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    })),
  );
}

/** Mounts the router view at `path`, so pages get their real route params and query. */
export async function mountAt(path: string, root: Component = RouterView) {
  stubMatchMedia();
  const router = createRouter({ history: createMemoryHistory(), routes });
  await router.push(path);
  const wrapper = mount(root, {
    global: { plugins: [router, createPinia(), [PrimeVue, primeVueConfig]] },
    attachTo: document.body,
  });
  await flushPromises();
  return { wrapper, router };
}
