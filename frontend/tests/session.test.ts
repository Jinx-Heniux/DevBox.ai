// Sign-in on the frontend (FR-1, FR-6, FR-7, FR-21, D-14, D-19, SPEC.md §14.2): the session
// store, sign-in links and initials, the sidebar's Provider group and account area, the
// "Sign-in did not complete" notice, and the Home panel's register link.
import { flushPromises } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { csrfMiddleware, type Me } from '@/api/client';
import App from '@/App.vue';
import { initials, signInHref, withoutSignInFlag } from '@/lib/signIn';
import { useSessionStore } from '@/stores/session';

import { CATEGORIES, mountAt, stubApi, type Routes } from './helpers';

const ME: Me = { handle: 'ada', display_name: 'Ada Lovelace', is_admin: false, csrf_token: 'tok' };

const catalog: Routes = {
  '/api/v1/categories': () => Response.json(CATEGORIES),
  '/api/v1/apps': () => Response.json({ items: [], total: 0, page: 1, page_size: 24 }),
};

const signedIn: Routes = { ...catalog, '/api/v1/me': () => Response.json(ME) };
const signedOut: Routes = {
  ...catalog,
  '/api/v1/me': () => Response.json({ detail: 'Not signed in' }, { status: 401 }),
};

/** The CSRF header the API client would put on a write right now. */
async function csrfHeader(): Promise<string | null> {
  const request = new Request('http://portal.test/api/v1/auth/logout', { method: 'POST' });
  const sent = (await csrfMiddleware.onRequest?.({ request } as never)) as Request;
  return sent.headers.get('X-CSRF-Token');
}

beforeEach(() => {
  setActivePinia(createPinia());
});

afterEach(() => {
  vi.unstubAllGlobals();
  document.body.replaceChildren();
});

describe('sign-in links (FR-6, D-19)', () => {
  it('returns to the page sign-in started from', () => {
    expect(signInHref('/apps?q=wiki&page=2')).toBe(
      '/api/v1/auth/github/login?next=%2Fapps%3Fq%3Dwiki%26page%3D2',
    );
  });

  it('drops the failed-sign-in flag and the hash, which the API refuses in next', () => {
    expect(withoutSignInFlag('/apps?sign_in=failed&q=wiki#main')).toBe('/apps?q=wiki');
    expect(signInHref('/apps?sort=name#main')).toBe(
      '/api/v1/auth/github/login?next=%2Fapps%3Fsort%3Dname',
    );
    expect(withoutSignInFlag('/categories?sign_in=failed')).toBe('/categories');
  });
});

describe('initials (D-14)', () => {
  it('takes the first letters of the first and last word of the display name', () => {
    expect(initials('Ada King Lovelace', 'ada')).toBe('AL');
    expect(initials('élodie durand', 'e')).toBe('ÉD');
  });

  it('falls back to the first two letters of the handle', () => {
    expect(initials(null, 'octocat')).toBe('OC');
    expect(initials('  ', 'x-y')).toBe('XY');
  });

  it('uses the first two letters of a one-word display name', () => {
    expect(initials('Grace', 'gh')).toBe('GR');
  });
});

describe('session store (§14.2)', () => {
  it('loads GET /me once and sends its CSRF token on writes (SEC-3)', async () => {
    const seen = stubApi(signedIn);
    const session = useSessionStore();
    await Promise.all([session.load(), session.load()]);
    await session.load();
    expect(seen.filter((path) => path === '/api/v1/me')).toHaveLength(1);
    expect(session.status).toBe('signed-in');
    expect(session.user?.handle).toBe('ada');
    expect(await csrfHeader()).toBe('tok');
  });

  it('is signed out when GET /me answers 401', async () => {
    stubApi(signedOut);
    const session = useSessionStore();
    await session.load();
    expect(session.status).toBe('signed-out');
    expect(session.user).toBeNull();
    expect(await csrfHeader()).toBeNull();
  });

  it('is signed out when GET /me cannot be reached', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('offline')));
    const session = useSessionStore();
    await session.load();
    expect(session.status).toBe('signed-out');
  });

  it('signing out ends the session on the server and forgets the user (FR-7)', async () => {
    const seen = stubApi({
      ...signedIn,
      '/api/v1/auth/logout': () => new Response(null, { status: 204 }),
    });
    const session = useSessionStore();
    await session.load();
    await session.signOut();
    expect(seen).toContain('/api/v1/auth/logout');
    expect(session.status).toBe('signed-out');
    expect(session.user).toBeNull();
    expect(await csrfHeader()).toBeNull();
    await session.load();
    expect(seen.filter((path) => path === '/api/v1/me')).toHaveLength(1);
  });

  it('treats a session that had already ended as signed out', async () => {
    stubApi({ ...signedIn, '/api/v1/auth/logout': () => new Response(null, { status: 401 }) });
    const session = useSessionStore();
    await session.load();
    await session.signOut();
    expect(session.status).toBe('signed-out');
  });

  it('stays signed in when sign-out fails', async () => {
    stubApi({ ...signedIn, '/api/v1/auth/logout': () => new Response(null, { status: 500 }) });
    const session = useSessionStore();
    await session.load();
    await expect(session.signOut()).rejects.toThrow('500');
    expect(session.status).toBe('signed-in');
  });
});

describe('sidebar account area (FR-1, FR-6, FR-7)', () => {
  const navLinks = (wrapper: Awaited<ReturnType<typeof mountAt>>['wrapper']) =>
    wrapper.findAll('nav[aria-label="Site"] a').map((a) => a.text());

  it('offers a visitor Sign in with GitHub, returning to the current page', async () => {
    stubApi(signedOut);
    const { wrapper } = await mountAt('/apps?q=wiki', App);
    const signIn = wrapper.find('.account a');
    expect(signIn.text()).toBe('Sign in with GitHub');
    expect(signIn.attributes('href')).toBe(signInHref('/apps?q=wiki'));
    expect(wrapper.text()).toContain('Sign in to register an app.');
    expect(navLinks(wrapper)).toEqual(['Home', 'Marketplace', 'Categories']);
  });

  it('shows neither the sign-in button nor a user while GET /me is loading', async () => {
    stubApi({ ...catalog, '/api/v1/me': () => new Promise<never>(() => {}) as never });
    const { wrapper } = await mountAt('/categories', App);
    expect(wrapper.find('.account').text()).toBe('');
  });

  it('shows a signed-in user the Provider group, their initials and handle', async () => {
    stubApi(signedIn);
    const { wrapper } = await mountAt('/categories', App);
    expect(navLinks(wrapper)).toEqual([
      'Home',
      'Marketplace',
      'Categories',
      'My apps',
      'Register an app',
    ]);
    expect(wrapper.find('#nav-provider').text()).toBe('Provider');
    const account = wrapper.find('.account');
    expect(account.find('.avatar').text()).toBe('AL');
    expect(account.find('.avatar').attributes('aria-hidden')).toBe('true');
    expect(account.text()).toContain('Ada Lovelace');
    expect(account.text()).toContain('@ada');
    expect(account.find('a').exists()).toBe(false);
  });

  it('signing out hides the Provider group and goes Home', async () => {
    stubApi({ ...signedIn, '/api/v1/auth/logout': () => new Response(null, { status: 204 }) });
    const { wrapper, router } = await mountAt('/categories', App);
    await wrapper.get('button.btn-quiet:not(.menu-btn)').trigger('click');
    // Home is loaded lazily, so the navigation takes more than one tick.
    await vi.waitFor(() => expect(router.currentRoute.value.path).toBe('/'));
    await flushPromises();
    expect(navLinks(wrapper)).toEqual(['Home', 'Marketplace', 'Categories']);
    expect(wrapper.find('.account a').text()).toBe('Sign in with GitHub');
    expect(document.activeElement?.id).toBe('main');
  });

  it('says so when sign-out fails, and keeps the user signed in', async () => {
    stubApi({ ...signedIn, '/api/v1/auth/logout': () => new Response(null, { status: 500 }) });
    const { wrapper, router } = await mountAt('/categories', App);
    await wrapper.get('button.btn-quiet:not(.menu-btn)').trigger('click');
    await flushPromises();
    expect(wrapper.find('.account [role="alert"]').text()).toBe('Could not sign out. Try again.');
    expect(router.currentRoute.value.path).toBe('/categories');
    expect(wrapper.find('.account').text()).toContain('@ada');
  });
});

describe('Sign-in did not complete (D-19)', () => {
  it('shows the notice with a retry that returns to the same page without the flag', async () => {
    stubApi(signedOut);
    const { wrapper } = await mountAt('/categories?sign_in=failed', App);
    const notice = wrapper.get('[role="alert"]');
    expect(notice.text()).toContain('Sign-in did not complete. Try again.');
    expect(notice.get('a').text()).toBe('Sign in with GitHub');
    expect(notice.get('a').attributes('href')).toBe(signInHref('/categories'));
  });

  it('shows no notice to a user who is signed in anyway', async () => {
    stubApi(signedIn);
    const { wrapper } = await mountAt('/categories?sign_in=failed', App);
    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
  });

  it('shows no notice without the flag', async () => {
    stubApi(signedOut);
    const { wrapper } = await mountAt('/categories?sign_in=other', App);
    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
  });
});

describe('Home provider panel (FR-21)', () => {
  const registerLink = (wrapper: Awaited<ReturnType<typeof mountAt>>['wrapper']) =>
    wrapper.get('[aria-labelledby="prov-title"] a');

  it('sends a visitor through sign-in to the register form', async () => {
    stubApi(signedOut);
    const { wrapper } = await mountAt('/', App);
    expect(registerLink(wrapper).attributes('href')).toBe(signInHref('/provider/apps/new'));
  });

  it('links a signed-in user straight to the register form', async () => {
    stubApi(signedIn);
    const { wrapper } = await mountAt('/', App);
    expect(registerLink(wrapper).attributes('href')).toBe('/provider/apps/new');
  });
});
