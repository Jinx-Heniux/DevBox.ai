<script setup lang="ts">
// FR-18, UX-8: the listing kind is always written out, never shown by colour alone.
import { computed } from 'vue';

const props = defineProps<{ kind: 'community' | 'maintainer_verified' }>();
const label = computed(() =>
  props.kind === 'maintainer_verified' ? 'Maintainer-verified' : 'Community listing',
);
</script>

<template>
  <span class="badge" :class="`badge-${kind}`">{{ label }}</span>
</template>

<style>
.badge {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  padding: 5px 8px;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 500;
  line-height: 1;
}

.badge-community {
  background: var(--bg);
  color: var(--ink);
  outline: 1px solid var(--control-border);
  outline-offset: -1px;
}

.card .badge-community {
  background: var(--panel);
}

.badge-maintainer_verified {
  background: var(--info-fill);
  color: var(--white);
}
</style>
