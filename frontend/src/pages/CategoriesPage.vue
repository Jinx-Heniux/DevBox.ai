<script setup lang="ts">
// FR-22: every category with title, blurb and app count, in sort order (FR-14).
import { onMounted } from 'vue';

import { api, unwrap } from '@/api/client';
import LoadState from '@/components/LoadState.vue';
import { useAsync } from '@/lib/useAsync';

const categories = useAsync(async () => unwrap(await api.GET('/api/v1/categories')));
onMounted(categories.run);
</script>

<template>
  <h1>Categories</h1>
  <LoadState
    class="block-sm"
    :loading="categories.loading.value"
    :show-skeleton="categories.showSkeleton.value"
    :error="categories.error.value"
    :empty="categories.data.value?.length === 0"
    error-message="Could not load categories."
    @retry="categories.run"
  >
    <ul class="category-list">
      <li v-for="cat in categories.data.value" :key="cat.id">
        <RouterLink class="card category-item" :to="`/categories/${cat.id}`">
          <span class="category-title">{{ cat.title }}</span>
          <span class="category-blurb muted">{{ cat.blurb }}</span>
          <span class="small muted"
            ><span class="mono">{{ cat.app_count }}</span>
            {{ cat.app_count === 1 ? 'app' : 'apps' }}</span
          >
        </RouterLink>
      </li>
    </ul>
    <template #empty><p>There are no categories yet.</p></template>
  </LoadState>
</template>

<style>
.category-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(280px, 100%), 1fr));
  gap: var(--space-4);
}

.category-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  height: 100%;
  color: var(--ink);
  text-decoration: none;
}

.category-item:hover {
  background: color-mix(in srgb, var(--primary) 16%, var(--bg));
}

.category-title {
  font-size: 1.125rem;
  font-weight: 600;
}

.category-blurb {
  flex: 1;
}
</style>
