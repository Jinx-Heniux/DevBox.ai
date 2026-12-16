<script setup lang="ts">
// App detail (FR-5, FR-18). Description Markdown goes through the allowlisted VNode renderer
// (SEC-7). Releases arrive as a second tab in M1; the report button with reports (step 9).
import { computed, onMounted, watch } from 'vue';

import { ApiError, api, unwrap } from '@/api/client';
import DateText from '@/components/DateText.vue';
import ExternalLink from '@/components/ExternalLink.vue';
import ListingBadge from '@/components/ListingBadge.vue';
import LoadState from '@/components/LoadState.vue';
import MarkdownView from '@/components/markdown/MarkdownView.vue';
import { useAsync } from '@/lib/useAsync';

const props = defineProps<{ slug: string }>();

const detail = useAsync(async () =>
  unwrap(await api.GET('/api/v1/apps/{slug}', { params: { path: { slug: props.slug } } })),
);
onMounted(detail.run);
watch(() => props.slug, detail.run);

const notFound = computed(
  () => detail.error.value instanceof ApiError && detail.error.value.status === 404,
);
const app = computed(() => detail.data.value);
const spdxUrl = computed(() =>
  app.value ? `https://spdx.org/licenses/${encodeURIComponent(app.value.license)}.html` : '',
);

watch(app, (a) => {
  if (a) document.title = `${a.name} · DevBox.ai`;
});
watch(notFound, (nf) => {
  if (nf) document.title = 'App not found · DevBox.ai';
});
</script>

<template>
  <section v-if="notFound" class="not-found" aria-labelledby="nf-title">
    <h1 id="nf-title">App not found</h1>
    <p>
      There is no app called <code>{{ slug }}</code>.
    </p>
    <RouterLink class="btn btn-quiet" to="/apps">Back to marketplace</RouterLink>
  </section>

  <LoadState
    v-else
    :loading="detail.loading.value"
    :show-skeleton="detail.showSkeleton.value"
    :error="detail.error.value"
    error-message="Could not load this app."
    @retry="detail.run"
  >
    <article v-if="app" class="detail">
      <header class="detail-head">
        <h1>{{ app.name }}</h1>
        <p class="lead">{{ app.summary }}</p>
        <div class="detail-badges">
          <ListingBadge :kind="app.listing_kind" />
        </div>
      </header>

      <p v-if="app.listing_kind === 'community'" class="notice">
        Community listing.
        <template v-if="app.provider_handle">
          Added by <span class="mono">@{{ app.provider_handle }}</span
          >, who has not shown they maintain this app.
        </template>
      </p>

      <div class="detail-body">
        <section class="detail-main" aria-labelledby="overview-title">
          <h2 id="overview-title" class="visually-hidden">Overview</h2>
          <MarkdownView v-if="app.description" :source="app.description" />
          <p v-else class="muted">The provider has not added a description.</p>
        </section>

        <aside class="detail-facts card" aria-labelledby="facts-title">
          <h2 id="facts-title" class="facts-title">About this app</h2>
          <dl>
            <div>
              <dt>Category</dt>
              <dd>
                <RouterLink :to="`/categories/${app.category.id}`">{{
                  app.category.title
                }}</RouterLink>
              </dd>
            </div>
            <div v-if="app.tags.length">
              <dt>Tech tags</dt>
              <dd>
                <ul class="tags">
                  <li v-for="tag in app.tags" :key="tag">
                    <RouterLink class="tag" :to="{ path: '/apps', query: { tag } }">{{
                      tag
                    }}</RouterLink>
                  </li>
                </ul>
              </dd>
            </div>
            <div>
              <dt>Licence</dt>
              <dd>
                <ExternalLink :href="spdxUrl"
                  ><span class="mono">{{ app.license }}</span></ExternalLink
                >
              </dd>
            </div>
            <div>
              <dt>Source code</dt>
              <dd><ExternalLink :href="app.repo_url">Source repository</ExternalLink></dd>
            </div>
            <div v-if="app.homepage_url">
              <dt>Homepage</dt>
              <dd><ExternalLink :href="app.homepage_url">Homepage</ExternalLink></dd>
            </div>
            <div v-if="app.provider_handle">
              <dt>Listed by</dt>
              <dd class="mono">@{{ app.provider_handle }}</dd>
            </div>
            <div v-if="app.published_at">
              <dt>Published</dt>
              <dd><DateText :value="app.published_at" /></dd>
            </div>
            <div>
              <dt>Last updated</dt>
              <dd><DateText :value="app.updated_at" /></dd>
            </div>
          </dl>
        </aside>
      </div>
    </article>
  </LoadState>
</template>

<style>
.detail-head {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.detail-head h1 {
  overflow-wrap: anywhere;
}

.detail-badges {
  display: flex;
  gap: var(--space-2);
  flex-wrap: wrap;
}

.notice {
  margin-top: var(--space-4);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-small);
  background: var(--bg);
}

.detail-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(240px, 300px);
  gap: var(--space-6);
  margin-top: var(--space-5);
  align-items: start;
}

@media (width <= 1023px) {
  .detail-body {
    grid-template-columns: minmax(0, 1fr);
  }
}

.detail-main {
  overflow-wrap: anywhere;
}

.facts-title {
  font-size: 1rem;
  margin-bottom: var(--space-3);
}

.detail-facts dl {
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.detail-facts dt {
  font-size: 0.875rem;
  color: var(--ink-muted);
}

.detail-facts dd {
  margin: 0;
  overflow-wrap: anywhere;
}
</style>
