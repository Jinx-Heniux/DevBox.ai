<script setup lang="ts">
// Marketplace (FR-2 – FR-4, FR-18, UX-2, UX-3). Search, filters, sort and page all live in the
// query string, so reload and back/forward restore the same view.
import Select from 'primevue/select';
import { computed, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { api, unwrap, type SortOrder } from '@/api/client';
import AppCard from '@/components/AppCard.vue';
import LoadState from '@/components/LoadState.vue';
import {
  PAGE_SIZE,
  hasFilters,
  pageCount,
  pageWindow,
  parseQuery,
  toQuery,
  type MarketplaceState,
} from '@/lib/marketplaceQuery';
import { useAsync } from '@/lib/useAsync';

const route = useRoute();
const router = useRouter();

const state = computed(() => parseQuery(route.query));
const searchText = ref(state.value.q);

const apps = useAsync(async () => {
  const s = state.value;
  return unwrap(
    await api.GET('/api/v1/apps', {
      params: {
        query: {
          q: s.q || undefined,
          category: s.category || undefined,
          tag: s.tags.length ? s.tags : undefined,
          sort: s.sort,
          page: s.page,
          page_size: PAGE_SIZE,
        },
      },
    }),
  );
});
const categories = useAsync(async () => unwrap(await api.GET('/api/v1/categories')));

onMounted(() => {
  void apps.run();
  void categories.run();
});
watch(
  () => route.fullPath,
  () => {
    if (route.name !== 'marketplace') return;
    searchText.value = state.value.q;
    void apps.run();
  },
);

function go(change: Partial<MarketplaceState>): void {
  // Any change other than the page itself starts again at page 1.
  const next = { ...state.value, page: 1, ...change };
  void router.push({ path: '/apps', query: toQuery(next) });
}

const categoryOptions = computed(() => [
  { label: 'All categories', value: '' },
  ...(categories.data.value ?? []).map((c) => ({ label: c.title, value: c.id })),
]);
const sortOptions: { label: string; value: SortOrder }[] = [
  { label: 'Newest first', value: 'newest' },
  { label: 'Name', value: 'name' },
];

const total = computed(() => apps.data.value?.total ?? 0);
const lastPage = computed(() => pageCount(total.value));
const pages = computed(() => pageWindow(state.value.page, lastPage.value));
const categoryTitle = computed(
  () => categories.data.value?.find((c) => c.id === state.value.category)?.title,
);
const heading = computed(() => categoryTitle.value ?? 'Marketplace');

watch(heading, (h) => {
  document.title = `${h} · DevBox.ai`;
});

function pageLink(page: number) {
  return { path: '/apps', query: toQuery({ ...state.value, page }) };
}
</script>

<template>
  <h1>{{ heading }}</h1>

  <div class="filters">
    <form class="search filter-search" role="search" @submit.prevent="go({ q: searchText.trim() })">
      <label for="market-q" class="label">Search apps</label>
      <div class="search-row">
        <div class="search-field">
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            aria-hidden="true"
          >
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-3.5-3.5" />
          </svg>
          <input
            id="market-q"
            v-model="searchText"
            class="input"
            type="search"
            name="q"
            maxlength="200"
            placeholder="For example: analytics, wiki, git"
          />
        </div>
        <button class="btn btn-primary" type="submit">Search</button>
      </div>
    </form>
    <div class="filter-field">
      <span id="market-category-label" class="label">Category</span>
      <Select
        :model-value="state.category"
        :options="categoryOptions"
        placeholder="All categories"
        option-label="label"
        option-value="value"
        scroll-height="none"
        aria-labelledby="market-category-label"
        @update:model-value="(v: string) => go({ category: v })"
      />
    </div>
    <div class="filter-field">
      <span id="market-sort-label" class="label">Sort by</span>
      <Select
        :model-value="state.sort"
        :options="sortOptions"
        option-label="label"
        option-value="value"
        scroll-height="none"
        aria-labelledby="market-sort-label"
        @update:model-value="(v: SortOrder) => go({ sort: v, page: 1 })"
      />
    </div>
  </div>

  <div v-if="state.tags.length" class="active-tags">
    <span class="small muted">Tech tags:</span>
    <ul>
      <li v-for="tag in state.tags" :key="tag">
        <button
          type="button"
          class="chip"
          @click="go({ tags: state.tags.filter((t) => t !== tag) })"
        >
          <span class="mono">{{ tag }}</span>
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            aria-hidden="true"
          >
            <path d="M6 6l12 12M18 6 6 18" />
          </svg>
          <span class="visually-hidden">Remove tag filter {{ tag }}</span>
        </button>
      </li>
    </ul>
  </div>

  <p class="result-count small muted" role="status">
    <template v-if="apps.data.value">
      <span class="mono">{{ total }}</span> {{ total === 1 ? 'app' : 'apps' }}
    </template>
  </p>

  <LoadState
    :loading="apps.loading.value"
    :show-skeleton="apps.showSkeleton.value"
    :error="apps.error.value"
    :empty="apps.data.value?.items.length === 0"
    error-message="Could not load apps."
    @retry="apps.run"
  >
    <template #skeleton>
      <ul class="app-grid" aria-hidden="true">
        <li v-for="n in 6" :key="n" class="skeleton"></li>
      </ul>
    </template>
    <ul class="app-grid">
      <AppCard
        v-for="app in apps.data.value?.items"
        :key="app.slug"
        :app="app"
        heading-level="h2"
      />
    </ul>
    <nav v-if="lastPage > 1" class="pagination" aria-label="Pages">
      <ul>
        <li>
          <!-- RouterLink marks any link to the same path as the current page, ignoring the query,
               so Previous and Next opt out explicitly. -->
          <RouterLink
            v-if="state.page > 1"
            class="page-link"
            :to="pageLink(state.page - 1)"
            :aria-current="undefined"
            >Previous</RouterLink
          >
        </li>
        <li v-for="(p, i) in pages" :key="p ?? `gap-${i}`">
          <span v-if="p === null" class="page-gap" aria-hidden="true">…</span>
          <RouterLink
            v-else
            class="page-link mono"
            :to="pageLink(p)"
            :aria-current="p === state.page ? 'page' : undefined"
            ><span class="visually-hidden">Page </span>{{ p }}</RouterLink
          >
        </li>
        <li>
          <RouterLink
            v-if="state.page < lastPage"
            class="page-link"
            :to="pageLink(state.page + 1)"
            :aria-current="undefined"
            >Next</RouterLink
          >
        </li>
      </ul>
    </nav>
    <template #empty>
      <div class="empty">
        <template v-if="hasFilters(state) || state.page > 1">
          <p>No apps match these filters.</p>
          <RouterLink class="btn btn-quiet" to="/apps">Clear filters</RouterLink>
        </template>
        <p v-else>No apps have been published yet.</p>
      </div>
    </template>
  </LoadState>
</template>

<style>
.filters {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(0, 1fr) minmax(0, 1fr);
  gap: var(--space-4);
  align-items: end;
  margin-top: var(--space-5);
}

.filter-search .label {
  flex-basis: 100%;
}

.search-row {
  display: flex;
  gap: var(--space-2);
  flex: 1;
  flex-wrap: wrap;
}

@media (width <= 1023px) {
  .filters {
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  }

  .filter-search {
    grid-column: 1 / -1;
  }
}

@media (width <= 479px) {
  .filters {
    grid-template-columns: minmax(0, 1fr);
  }
}

.active-tags {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  flex-wrap: wrap;
  margin-top: var(--space-4);
}

.active-tags ul {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  gap: var(--space-2);
  flex-wrap: wrap;
}

.chip {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  min-height: 32px;
  padding: var(--space-1) var(--space-3);
  border: 1px solid var(--control-border);
  border-radius: 999px;
  background: var(--panel);
  color: var(--ink);
  font: inherit;
  font-size: 0.875rem;
  cursor: pointer;
}

.chip svg {
  width: 14px;
  height: 14px;
}

.result-count {
  min-height: 1.5em;
  margin: var(--space-4) 0;
}

.empty {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-3);
  padding: var(--space-5);
  border-radius: var(--radius);
  background: var(--bg);
}

.pagination ul {
  list-style: none;
  margin: var(--space-5) 0 0;
  padding: 0;
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  align-items: center;
}

.page-link {
  display: inline-grid;
  place-items: center;
  min-width: 44px;
  min-height: 44px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-small);
  background: var(--bg);
  color: var(--ink);
  text-decoration: none;
}

.page-link[aria-current='page'] {
  background: color-mix(in srgb, var(--primary) 16%, transparent);
  font-weight: 600;
}

.page-gap {
  padding: 0 var(--space-1);
}
</style>
