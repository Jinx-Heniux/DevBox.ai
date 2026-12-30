<script setup lang="ts">
// The foot of the sidebar: "Sign in with GitHub" for visitors (mockup D), or the signed-in user
// with their initials and a Sign out button (FR-6, FR-7, D-14). Nothing shows while `GET /me`
// is still loading, so a signed-in user never sees the sign-in button flash.
import { computed, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import SignInButton from '@/components/SignInButton.vue';
import { initials } from '@/lib/signIn';
import { useSessionStore } from '@/stores/session';

const session = useSessionStore();
const route = useRoute();
const router = useRouter();

const signingOut = ref(false);
const signOutFailed = ref(false);

const avatar = computed(() =>
  session.user ? initials(session.user.display_name, session.user.handle) : '',
);

async function signOut(): Promise<void> {
  signingOut.value = true;
  signOutFailed.value = false;
  try {
    await session.signOut();
    // Home, so no page keeps showing what only the signed-in user could see. The Sign out button
    // is gone now, so focus moves to the main area, also when already on Home (UX-6).
    await router.push('/');
    document.getElementById('main')?.focus({ preventScroll: true });
  } catch {
    signOutFailed.value = true;
  } finally {
    signingOut.value = false;
  }
}
</script>

<template>
  <div class="account">
    <template v-if="session.status === 'signed-out'">
      <SignInButton :next="route.fullPath" />
      <p class="small muted">Sign in to register an app.</p>
    </template>
    <template v-else-if="session.user">
      <div class="account-user">
        <span class="avatar" aria-hidden="true">{{ avatar }}</span>
        <div class="account-names">
          <p v-if="session.user.display_name" class="account-name">
            {{ session.user.display_name }}
          </p>
          <p class="small muted mono">@{{ session.user.handle }}</p>
        </div>
      </div>
      <button type="button" class="btn btn-quiet" :disabled="signingOut" @click="signOut">
        Sign out
      </button>
      <p v-if="signOutFailed" class="small account-error" role="alert">
        Could not sign out. Try again.
      </p>
    </template>
  </div>
</template>

<style>
.account {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.account-user {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 0 var(--space-2);
  min-width: 0;
}

.avatar {
  display: inline-flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--secondary);
  color: var(--midnight);
  font-weight: 600;
}

.account-names {
  min-width: 0;
}

.account-names p {
  overflow-wrap: anywhere;
}

.account-name {
  font-weight: 600;
}

.account-error {
  color: var(--alert);
}
</style>
