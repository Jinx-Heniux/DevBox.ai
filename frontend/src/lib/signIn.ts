// Sign-in links and the signed-in user's initials (FR-6, D-14, D-19).
//
// Sign-in is a full-page trip: the browser goes to the API, which sends it on to GitHub and,
// once GitHub sends it back, to `next`. A sign-in that does not complete comes back to `next`
// with `?sign_in=failed` (D-19), so that flag is removed before a path is used as `next` again.

const LOGIN_PATH = '/api/v1/auth/github/login';

/** The query parameter the API adds when sign-in does not complete (D-19). */
export const SIGN_IN_FLAG = 'sign_in';

/**
 * `fullPath` as a sign-in `next`: without the `sign_in` flag and without the hash, keeping every
 * other query parameter. The API refuses a `next` with a fragment and would fall back to `/`
 * (`backend/app/auth/tokens.py`); the skip link alone adds `#main` to the address.
 */
export function withoutSignInFlag(fullPath: string): string {
  const url = new URL(fullPath, 'http://portal.invalid');
  url.searchParams.delete(SIGN_IN_FLAG);
  return url.pathname + url.search;
}

/** Where a "Sign in with GitHub" link points, returning to `next` afterwards. */
export function signInHref(next: string): string {
  return `${LOGIN_PATH}?${new URLSearchParams({ next: withoutSignInFlag(next) }).toString()}`;
}

/**
 * Up to two letters for the avatar, which shows initials instead of the GitHub picture
 * (D-14, PRIV-4): the first letters of the first and last word of the display name, or the
 * first two letters of the handle when there is no display name or it has one word.
 */
export function initials(displayName: string | null, handle: string): string {
  const words = (displayName ?? '').split(/\s+/).filter((word) => /\p{L}|\p{N}/u.test(word));
  if (words.length >= 2) {
    return (firstLetter(words[0] ?? '') + firstLetter(words[words.length - 1] ?? '')).toUpperCase();
  }
  const single = words[0] ?? handle;
  return Array.from(single.replace(/[^\p{L}\p{N}]/gu, ''))
    .slice(0, 2)
    .join('')
    .toUpperCase();
}

function firstLetter(word: string): string {
  return Array.from(word).find((char) => /\p{L}|\p{N}/u.test(char)) ?? '';
}
