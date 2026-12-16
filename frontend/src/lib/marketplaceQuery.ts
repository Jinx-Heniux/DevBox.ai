// The marketplace view lives in the query string (UX-2, FR-3, FR-4): parse it defensively and
// write back only what differs from the defaults, so URLs stay short and shareable.
import type { LocationQuery, LocationQueryRaw } from 'vue-router';

import type { SortOrder } from '@/api/client';

export const PAGE_SIZE = 24;
const MAX_TAGS = 10;

export interface MarketplaceState {
  q: string;
  category: string;
  tags: string[];
  sort: SortOrder;
  page: number;
}

function first(value: LocationQuery[string] | undefined): string {
  const v = Array.isArray(value) ? value[0] : value;
  return typeof v === 'string' ? v : '';
}

function all(value: LocationQuery[string] | undefined): string[] {
  const values = Array.isArray(value) ? value : [value];
  return values.filter((v): v is string => typeof v === 'string' && v.trim() !== '');
}

export function parseQuery(query: LocationQuery): MarketplaceState {
  const page = Number.parseInt(first(query.page), 10);
  return {
    q: first(query.q).trim(),
    category: first(query.category).trim(),
    tags: [...new Set(all(query.tag).map((t) => t.trim()))].slice(0, MAX_TAGS),
    sort: first(query.sort) === 'name' ? 'name' : 'newest',
    page: Number.isFinite(page) && page >= 1 ? page : 1,
  };
}

export function toQuery(state: MarketplaceState): LocationQueryRaw {
  const query: LocationQueryRaw = {};
  if (state.q) query.q = state.q;
  if (state.category) query.category = state.category;
  if (state.tags.length) query.tag = state.tags;
  if (state.sort !== 'newest') query.sort = state.sort;
  if (state.page > 1) query.page = String(state.page);
  return query;
}

export function hasFilters(state: MarketplaceState): boolean {
  return Boolean(state.q || state.category || state.tags.length);
}

export function pageCount(total: number, pageSize: number = PAGE_SIZE): number {
  return Math.max(1, Math.ceil(total / pageSize));
}

/** Page links to show: first, last and up to two either side of the current page. */
export function pageWindow(current: number, last: number): (number | null)[] {
  const pages = new Set([1, last]);
  for (let p = current - 2; p <= current + 2; p++) if (p >= 1 && p <= last) pages.add(p);
  const sorted = [...pages].sort((a, b) => a - b);
  const result: (number | null)[] = [];
  sorted.forEach((p, i) => {
    const prev = sorted[i - 1];
    if (prev !== undefined && p - prev > 1) result.push(null); // gap
    result.push(p);
  });
  return result;
}
