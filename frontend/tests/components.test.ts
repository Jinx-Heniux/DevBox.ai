// UX-3, UX-8, UX-11, UX-13: shared components.
import { flushPromises, mount } from '@vue/test-utils';
import { describe, expect, it, vi } from 'vitest';
import { defineComponent, h, nextTick } from 'vue';

import DateText from '@/components/DateText.vue';
import ExternalLink from '@/components/ExternalLink.vue';
import ListingBadge from '@/components/ListingBadge.vue';
import LoadState from '@/components/LoadState.vue';
import { absoluteDate, formatDate, relativeDate } from '@/lib/dates';
import { safeExternalHref } from '@/lib/urls';
import { SKELETON_DELAY_MS, useAsync } from '@/lib/useAsync';

describe('ListingBadge (UX-8)', () => {
  it('always carries a text label', () => {
    expect(mount(ListingBadge, { props: { kind: 'community' } }).text()).toBe('Community listing');
    expect(mount(ListingBadge, { props: { kind: 'maintainer_verified' } }).text()).toBe(
      'Maintainer-verified',
    );
  });
});

describe('ExternalLink (UX-11)', () => {
  it('opens a new tab safely and says so to screen readers', () => {
    const a = mount(ExternalLink, {
      props: { href: 'https://example.org' },
      slots: { default: 'Source' },
    }).find('a');
    expect(a.attributes('target')).toBe('_blank');
    expect(a.attributes('rel')).toBe('noopener noreferrer');
    expect(a.find('.visually-hidden').text()).toBe('(opens in a new tab)');
    expect(a.find('svg').attributes('aria-hidden')).toBe('true');
  });

  it.each([
    'javascript:alert(1)',
    'JavaScript:alert(1)',
    ' javascript:alert(1)',
    'data:text/html,x',
    'http://example.org',
    'vbscript:x',
    '/relative',
    '//example.org',
    '',
  ])('renders %j as plain text, not a link (SEC-7, review #035 R-4)', (href) => {
    const w = mount(ExternalLink, { props: { href }, slots: { default: 'Source' } });
    expect(w.find('a').exists()).toBe(false);
    expect(w.text()).toBe('Source');
  });

  it('normalises the URL it links to', () => {
    const a = mount(ExternalLink, { props: { href: 'https://Example.org/a b' } }).find('a');
    expect(a.attributes('href')).toBe('https://example.org/a%20b');
  });
});

describe('safeExternalHref', () => {
  it('accepts absolute https URLs only', () => {
    expect(safeExternalHref('https://a.example/x')).toBe('https://a.example/x');
    for (const bad of ['mailto:a@example.org', 'http://a.example', 'javascript:x', null]) {
      expect(safeExternalHref(bad)).toBeNull();
    }
  });
});

describe('dates (UX-13)', () => {
  const now = new Date('2026-12-15T12:00:00Z');

  it('shows an absolute date and a relative hint', () => {
    const value = new Date('2026-12-12T12:00:00Z');
    expect(absoluteDate(value, 'en-GB')).toBe('12 Dec 2026');
    expect(relativeDate(value, now, 'en-GB')).toBe('3 days ago');
    expect(formatDate(value, now, 'en-GB')).toBe('12 Dec 2026 · 3 days ago');
  });

  it('picks the largest sensible unit', () => {
    expect(relativeDate(new Date('2026-12-15T11:30:00Z'), now, 'en')).toBe('30 minutes ago');
    expect(relativeDate(new Date('2026-12-14T12:00:00Z'), now, 'en')).toBe('yesterday');
    expect(relativeDate(new Date('2026-11-01T12:00:00Z'), now, 'en')).toBe('last month');
    expect(relativeDate(new Date('2025-12-01T12:00:00Z'), now, 'en')).toBe('last year');
    expect(relativeDate(now, now, 'en')).toBe('this minute');
  });

  it('renders a machine-readable <time>', () => {
    const wrapper = mount(DateText, { props: { value: '2026-12-12T12:00:00Z' } });
    expect(wrapper.find('time').attributes('datetime')).toBe('2026-12-12T12:00:00Z');
    expect(wrapper.text()).toContain('·');
  });
});

describe('LoadState (UX-3)', () => {
  const base = {
    loading: false,
    showSkeleton: false,
    error: undefined,
    errorMessage: 'Could not load apps.',
  };

  it('shows the content when loaded', () => {
    const w = mount(LoadState, { props: base, slots: { default: 'DATA', empty: 'EMPTY' } });
    expect(w.text()).toBe('DATA');
  });

  it('shows the empty slot when empty', () => {
    const w = mount(LoadState, {
      props: { ...base, empty: true },
      slots: { default: 'DATA', empty: 'EMPTY' },
    });
    expect(w.text()).toBe('EMPTY');
  });

  it('shows nothing while loading before the skeleton delay', () => {
    const w = mount(LoadState, { props: { ...base, loading: true }, slots: { default: 'DATA' } });
    expect(w.text()).toBe('');
    expect(w.find('[data-testid="skeleton"]').exists()).toBe(false);
  });

  it('shows the skeleton once asked to', () => {
    const w = mount(LoadState, { props: { ...base, loading: true, showSkeleton: true } });
    expect(w.find('[data-testid="skeleton"]').exists()).toBe(true);
    expect(w.attributes('aria-busy')).toBe('true');
  });

  it('says what failed and offers Try again', async () => {
    const w = mount(LoadState, {
      props: { ...base, error: new Error('x') },
      slots: { default: 'DATA' },
    });
    expect(w.find('[role="alert"]').text()).toContain('Could not load apps.');
    const button = w.find('button');
    expect(button.text()).toBe('Try again');
    await button.trigger('click');
    expect(w.emitted('retry')).toHaveLength(1);
  });
});

describe('useAsync (UX-3)', () => {
  function harness<T>(loader: () => Promise<T>) {
    let state!: ReturnType<typeof useAsync<T>>;
    mount(
      defineComponent({
        setup() {
          state = useAsync(loader);
          return () => h('div');
        },
      }),
    );
    return state;
  }

  it('shows the skeleton only after 300 ms', async () => {
    vi.useFakeTimers();
    let resolve!: (v: number) => void;
    const state = harness(() => new Promise<number>((r) => (resolve = r)));
    const running = state.run();
    expect(state.loading.value).toBe(true);
    vi.advanceTimersByTime(SKELETON_DELAY_MS - 1);
    expect(state.showSkeleton.value).toBe(false);
    vi.advanceTimersByTime(1);
    expect(state.showSkeleton.value).toBe(true);
    resolve(7);
    await running;
    expect(state.showSkeleton.value).toBe(false);
    expect(state.data.value).toBe(7);
    vi.useRealTimers();
  });

  it('never shows the skeleton for a fast response', async () => {
    vi.useFakeTimers();
    const state = harness(async () => 1);
    await state.run();
    vi.advanceTimersByTime(1000);
    expect(state.showSkeleton.value).toBe(false);
    vi.useRealTimers();
  });

  it('keeps the error and clears it on retry', async () => {
    let fail = true;
    const state = harness(async () => {
      if (fail) throw new Error('down');
      return 'ok';
    });
    await state.run();
    expect(state.error.value).toBeInstanceOf(Error);
    fail = false;
    await state.run();
    expect(state.error.value).toBeUndefined();
    expect(state.data.value).toBe('ok');
  });

  it('ignores a slow earlier response that finishes after a later one', async () => {
    const resolvers: ((v: string) => void)[] = [];
    const state = harness(() => new Promise<string>((r) => resolvers.push(r)));
    const first = state.run();
    const second = state.run();
    resolvers[1]?.('second');
    await second;
    resolvers[0]?.('first');
    await first;
    await nextTick();
    await flushPromises();
    expect(state.data.value).toBe('second');
  });
});
