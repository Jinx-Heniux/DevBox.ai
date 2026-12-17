<script setup lang="ts">
// A marketplace card (FR-2, FR-18).
import { computed } from 'vue';
import { RouterLink } from 'vue-router';

import type { AppSummary } from '@/api/client';

import DateText from './DateText.vue';
import ListingBadge from './ListingBadge.vue';

const props = defineProps<{ app: AppSummary; headingLevel?: 'h2' | 'h3' }>();
const initial = computed(() => props.app.name.trim().charAt(0).toUpperCase() || '?');
</script>

<template>
  <li class="card app-card">
    <div class="app-head">
      <span class="app-tile" aria-hidden="true">{{ initial }}</span>
      <div>
        <component :is="headingLevel ?? 'h3'" class="app-name">
          <RouterLink :to="`/apps/${app.slug}`">{{ app.name }}</RouterLink>
        </component>
        <p class="small muted">{{ app.category.title }}</p>
      </div>
    </div>
    <p class="app-summary">{{ app.summary }}</p>
    <ul v-if="app.tags.length" class="tags" aria-label="Tech tags">
      <li v-for="tag in app.tags" :key="tag">
        <RouterLink class="tag" :to="{ path: '/apps', query: { tag } }">{{ tag }}</RouterLink>
      </li>
    </ul>
    <div class="app-foot">
      <span v-if="app.provider_handle" class="small muted"
        >by <span class="mono">@{{ app.provider_handle }}</span></span
      >
      <ListingBadge :kind="app.listing_kind" />
    </div>
    <p v-if="app.published_at" class="small muted">
      Published <DateText :value="app.published_at" />
    </p>
  </li>
</template>

<style>
.app-grid {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(260px, 100%), 1fr));
  gap: var(--space-4);
}

.app-card {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}

.app-head {
  display: flex;
  gap: var(--space-3);
  align-items: center;
}

.app-name {
  font-size: 1.0625rem;
  overflow-wrap: anywhere;
}

.app-name a {
  color: var(--ink);
  text-decoration: none;
}

.app-name a:hover {
  text-decoration: underline;
}

.app-tile {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  background: var(--panel);
  font-weight: 600;
  flex: none;
}

.app-summary {
  flex: 1;
  overflow-wrap: anywhere;
}

.app-foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-2);
  flex-wrap: wrap;
}
</style>
