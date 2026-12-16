<script setup lang="ts">
// UX-11: links that leave DevBox open in a new tab, carry an icon, tell screen readers, and
// never give the other site a handle on this page.
defineProps<{ href: string }>();
</script>

<template>
  <a :href="href" target="_blank" rel="noopener noreferrer" class="external-link"
    ><slot /><svg
      class="external-icon"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="2"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" /></svg
    ><span class="visually-hidden"> (opens in a new tab)</span></a
  >
</template>

<style>
.external-icon {
  width: 0.9em;
  height: 0.9em;
  margin-left: 0.2em;
  vertical-align: -0.1em;
}
</style>
