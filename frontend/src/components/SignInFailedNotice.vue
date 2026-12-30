<script setup lang="ts">
// "Sign-in did not complete" (D-19, SPEC.md §6.4). The API sends the browser back to the page
// sign-in started from with `?sign_in=failed`; the notice shows while that flag is in the URL
// and offers to try again, returning to the same page without the flag. A user who is signed in
// anyway (for example after a failed attempt in a second tab) is not asked to sign in.
import { computed } from 'vue';
import { useRoute } from 'vue-router';

import SignInButton from '@/components/SignInButton.vue';
import { SIGN_IN_FLAG } from '@/lib/signIn';
import { useSessionStore } from '@/stores/session';

const route = useRoute();
const session = useSessionStore();

const failed = computed(() => route.query[SIGN_IN_FLAG] === 'failed' && !session.signedIn);
</script>

<template>
  <div v-if="failed" class="sign-in-failed" role="alert">
    <p>Sign-in did not complete. Try again.</p>
    <SignInButton :next="route.fullPath" />
  </div>
</template>

<style>
.sign-in-failed {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  margin-bottom: var(--space-5);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-small);
  background: var(--bg);
}

.sign-in-failed p {
  font-weight: 600;
}
</style>
