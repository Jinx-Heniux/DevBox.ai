// Who is signed in (SPEC.md §14.2). Loads `GET /me` once when the portal starts; sign-in is a
// full-page trip through GitHub, so the next start after it loads the new session. Sign-out
// ends the session on the server (FR-7) and forgets the user and the CSRF token here.
import { defineStore } from 'pinia';
import { computed, ref } from 'vue';

import { api, ApiError, setCsrfToken, type Me } from '@/api/client';

export type SessionStatus = 'loading' | 'signed-out' | 'signed-in';

export const useSessionStore = defineStore('session', () => {
  const user = ref<Me | null>(null);
  const status = ref<SessionStatus>('loading');
  let loaded: Promise<void> | null = null;

  const signedIn = computed(() => status.value === 'signed-in');

  function forget(): void {
    user.value = null;
    setCsrfToken(null);
    status.value = 'signed-out';
  }

  async function fetchMe(): Promise<void> {
    try {
      const { data, response } = await api.GET('/api/v1/me');
      if (response.ok && data !== undefined) {
        user.value = data;
        setCsrfToken(data.csrf_token);
        status.value = 'signed-in';
        return;
      }
    } catch {
      // Network failure: shown as signed out; the server still authorises every request.
    }
    forget();
  }

  /** Loads the session once; later calls share the first request. */
  function load(): Promise<void> {
    loaded ??= fetchMe();
    return loaded;
  }

  /**
   * Ends the session (FR-7). A 401 means it had already ended, which is what was asked for;
   * anything else throws ApiError and leaves the user signed in.
   */
  async function signOut(): Promise<void> {
    const { response, error } = await api.POST('/api/v1/auth/logout');
    if (!response.ok && response.status !== 401) {
      throw new ApiError(response.status, error);
    }
    forget();
    loaded = Promise.resolve();
  }

  return { user, status, signedIn, load, signOut };
});
