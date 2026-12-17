<script setup lang="ts">
// UX-3: every data view has loading, empty and error states. The skeleton shows only after
// SKELETON_DELAY_MS, and an error says what failed and offers Try again.
defineProps<{
  loading: boolean;
  showSkeleton: boolean;
  error: unknown;
  empty?: boolean;
  errorMessage: string;
}>();
defineEmits<{ retry: [] }>();
</script>

<template>
  <div class="load-state" :aria-busy="loading">
    <div v-if="error" class="load-error" role="alert">
      <p>{{ errorMessage }}</p>
      <button type="button" class="btn btn-quiet" @click="$emit('retry')">Try again</button>
    </div>
    <div v-else-if="loading && showSkeleton" class="skeleton-wrap" data-testid="skeleton">
      <span class="visually-hidden">Loading</span>
      <slot name="skeleton">
        <div class="skeleton" aria-hidden="true"></div>
      </slot>
    </div>
    <template v-else-if="!loading && empty">
      <slot name="empty" />
    </template>
    <template v-else-if="!loading">
      <slot />
    </template>
  </div>
</template>

<style>
.load-error {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-4);
  padding: var(--space-4);
  border-radius: var(--radius);
  background: var(--bg);
  color: var(--alert);
  font-weight: 500;
}

.skeleton {
  min-height: 96px;
  border-radius: var(--radius);
  background: var(--bg);
}
</style>
