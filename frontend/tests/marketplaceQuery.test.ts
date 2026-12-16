// UX-2, FR-3, FR-4: the marketplace view round-trips through the query string.
import { describe, expect, it } from 'vitest';

import { hasFilters, pageCount, pageWindow, parseQuery, toQuery } from '@/lib/marketplaceQuery';

describe('marketplace query', () => {
  it('defaults to newest, page 1, no filters', () => {
    expect(parseQuery({})).toEqual({ q: '', category: '', tags: [], sort: 'newest', page: 1 });
    expect(toQuery(parseQuery({}))).toEqual({});
  });

  it('round-trips every field', () => {
    const query = {
      q: 'wiki',
      category: 'content',
      tag: ['go', 'sqlite'],
      sort: 'name',
      page: '3',
    };
    expect(toQuery(parseQuery(query))).toEqual(query);
  });

  it('takes a single tag as a list', () => {
    expect(parseQuery({ tag: 'go' }).tags).toEqual(['go']);
  });

  it('rejects bad values instead of failing', () => {
    const s = parseQuery({
      page: '-4',
      sort: 'evil',
      tag: ['', 'go', 'go', null],
      q: ['  a ', 'b'],
    });
    expect(s).toEqual({ q: 'a', category: '', tags: ['go'], sort: 'newest', page: 1 });
    expect(parseQuery({ page: 'abc' }).page).toBe(1);
  });

  it('caps the number of tags at 10', () => {
    const tags = Array.from({ length: 15 }, (_, i) => `t${i}`);
    expect(parseQuery({ tag: tags }).tags).toHaveLength(10);
  });

  it('knows when filters are set', () => {
    expect(hasFilters(parseQuery({}))).toBe(false);
    expect(hasFilters(parseQuery({ sort: 'name', page: '2' }))).toBe(false);
    expect(hasFilters(parseQuery({ tag: 'go' }))).toBe(true);
  });

  it('counts pages at 24 per page', () => {
    expect(pageCount(0)).toBe(1);
    expect(pageCount(24)).toBe(1);
    expect(pageCount(25)).toBe(2);
  });

  it('shows a window of pages with gaps', () => {
    expect(pageWindow(1, 1)).toEqual([1]);
    expect(pageWindow(1, 5)).toEqual([1, 2, 3, null, 5]);
    expect(pageWindow(10, 20)).toEqual([1, null, 8, 9, 10, 11, 12, null, 20]);
    expect(pageWindow(20, 20)).toEqual([1, null, 18, 19, 20]);
  });
});
