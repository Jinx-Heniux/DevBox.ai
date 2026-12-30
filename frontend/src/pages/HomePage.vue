<script setup lang="ts">
// Home (FR-21, mockup D: docs/mockups/home-d-mix-a-c.html). Copy from SPEC.md §6.4.
import { onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';

import { api, unwrap } from '@/api/client';
import AppCard from '@/components/AppCard.vue';
import LoadState from '@/components/LoadState.vue';
import { homeSteps } from '@/config/milestone';
import { signInHref } from '@/lib/signIn';
import { useAsync } from '@/lib/useAsync';
import { useSessionStore } from '@/stores/session';

const REGISTER_PATH = '/provider/apps/new';

const router = useRouter();
const session = useSessionStore();
const query = ref('');
const steps = homeSteps();

// One request feeds the app count (section 1) and the recent apps (section 4).
const recent = useAsync(async () =>
  unwrap(await api.GET('/api/v1/apps', { params: { query: { page_size: 3, sort: 'newest' } } })),
);
const categories = useAsync(async () => unwrap(await api.GET('/api/v1/categories')));

onMounted(() => {
  void recent.run();
  void categories.run();
});

function search(): void {
  const q = query.value.trim();
  void router.push({ path: '/apps', query: q ? { q } : {} });
}
</script>

<template>
  <section class="hero" aria-labelledby="home-title">
    <h1 id="home-title">DevBox.ai</h1>
    <p class="lead">Find open-source apps, try them, and run your own copy. Free to use.</p>
    <form class="search search-big" role="search" @submit.prevent="search">
      <label for="home-q" class="visually-hidden">Search apps</label>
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
          id="home-q"
          v-model="query"
          class="input"
          name="q"
          type="search"
          maxlength="200"
          placeholder="For example: analytics, wiki, git"
        />
      </div>
      <button class="btn btn-primary" type="submit">Search</button>
    </form>
    <LoadState
      :loading="recent.loading.value"
      :show-skeleton="recent.showSkeleton.value"
      :error="recent.error.value"
      error-message="Could not load the number of apps."
      @retry="recent.run"
    >
      <template #skeleton><p class="small muted">Loading</p></template>
      <p class="small muted" data-testid="app-count">
        <span class="mono">{{ recent.data.value?.total }}</span> published
        {{ recent.data.value?.total === 1 ? 'app' : 'apps' }}
      </p>
    </LoadState>
  </section>

  <section class="block" aria-labelledby="how-title">
    <h2 id="how-title">How it works</h2>
    <ol class="steps">
      <li v-for="step in steps" :key="step.number" class="step" :class="`step-${step.number}`">
        <span class="step-num mono" aria-hidden="true">{{ step.number }}</span>
        <h3>{{ step.title }}</h3>
        <p>{{ step.body }}</p>
        <span class="step-status">{{ step.status }}</span>
      </li>
    </ol>
  </section>

  <section class="block" aria-labelledby="cat-title">
    <div class="section-head">
      <h2 id="cat-title">Browse by category</h2>
      <RouterLink class="more" to="/categories"
        >All categories
        <svg
          class="more-icon"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          aria-hidden="true"
        >
          <path d="M5 12h14M13 6l6 6-6 6" />
        </svg>
      </RouterLink>
    </div>
    <LoadState
      :loading="categories.loading.value"
      :show-skeleton="categories.showSkeleton.value"
      :error="categories.error.value"
      :empty="categories.data.value?.length === 0"
      error-message="Could not load categories."
      @retry="categories.run"
    >
      <ul class="cat-grid">
        <li v-for="cat in categories.data.value" :key="cat.id">
          <RouterLink class="cat" :to="`/categories/${cat.id}`">
            <span>{{ cat.title }}</span>
            <span class="mono muted"
              >{{ cat.app_count }}<span class="visually-hidden"> apps</span></span
            >
          </RouterLink>
        </li>
      </ul>
      <template #empty><p>There are no categories yet.</p></template>
    </LoadState>
  </section>

  <section class="block" aria-labelledby="new-title">
    <div class="section-head">
      <h2 id="new-title">Recently published</h2>
      <RouterLink class="more" to="/apps"
        >See all apps
        <svg
          class="more-icon"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          aria-hidden="true"
        >
          <path d="M5 12h14M13 6l6 6-6 6" />
        </svg>
      </RouterLink>
    </div>
    <LoadState
      :loading="recent.loading.value"
      :show-skeleton="recent.showSkeleton.value"
      :error="recent.error.value"
      :empty="recent.data.value?.items.length === 0"
      error-message="Could not load apps."
      @retry="recent.run"
    >
      <ul class="app-grid">
        <AppCard v-for="app in recent.data.value?.items" :key="app.slug" :app="app" />
      </ul>
      <template #empty><p>No apps have been published yet.</p></template>
    </LoadState>
  </section>

  <section class="card provider block" aria-labelledby="prov-title">
    <div>
      <h2 id="prov-title">Maintain an open-source app?</h2>
      <p class="muted">
        List it so people can find it. You need a GitHub account and a public source repository.
      </p>
    </div>
    <!-- Visitors go through sign-in and land on the form (FR-21, FR-6). -->
    <a
      v-if="session.status === 'signed-out'"
      class="btn btn-primary"
      :href="signInHref(REGISTER_PATH)"
      >Register an app</a
    >
    <RouterLink v-else class="btn btn-primary" :to="REGISTER_PATH">Register an app</RouterLink>
  </section>
</template>

<style>
.hero {
  max-width: 720px;
  margin: var(--space-6) auto var(--space-7);
  text-align: center;
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.hero h1 {
  font-size: 2.5rem;
}

.lead {
  font-size: 1.25rem;
  color: var(--ink-muted);
}

.search-big {
  margin-top: var(--space-2);
  text-align: left;
}

.search-big .input {
  min-height: 56px;
  font-size: 1.125rem;
}

.search-big .btn {
  min-height: 56px;
  padding: 0 28px;
}

/* Phone: the button wraps below the field, so it spans the full width like the field (N-1) */
@media (width <= 767px) {
  .search-big .btn {
    flex: 1 1 100%;
  }

  /* 16px keeps iOS from zooming on focus; the tighter padding fits the §6.4 placeholder at 360px (N-2) */
  .search-big .input {
    padding-right: 10px;
    padding-left: 40px;
    font-size: 1rem;
  }
}

.block {
  margin-top: var(--space-7);
}

.section-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: var(--space-4);
  margin-bottom: var(--space-4);
  flex-wrap: wrap;
}

/* Arrow as an icon beside the label, outside the underline (mockup D) */
.more {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
}

.more-icon {
  width: 18px;
  height: 18px;
  flex: none;
}

.steps {
  list-style: none;
  margin: var(--space-4) 0 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr));
  gap: var(--space-4);
}

.step {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: 20px;
  border-radius: var(--radius);
  color: var(--on-primary);
}

.step p {
  flex: 1;
}

.step-1 {
  background: var(--primary);
}

.step-2 {
  background: var(--secondary);
}

.step-3 {
  background: var(--tertiary);
}

.step-num {
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--white) 55%, transparent);
  font-size: 0.875rem;
}

.step-status {
  align-self: flex-start;
  padding: var(--space-1) var(--space-2);
  border-radius: 999px;
  background: var(--white);
  color: var(--midnight);
  font-size: 0.75rem;
  font-weight: 600;
}

.cat-grid {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(220px, 100%), 1fr));
  gap: var(--space-3);
}

.cat {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-3);
  min-height: 56px;
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius);
  background: var(--bg);
  color: var(--ink);
  font-weight: 500;
  text-decoration: none;
}

.cat:hover {
  background: color-mix(in srgb, var(--primary) 16%, var(--bg));
}

.provider {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-5);
  padding: var(--space-5);
  flex-wrap: wrap;
}

.provider h2 {
  font-size: 1.25rem;
  margin-bottom: var(--space-1);
}
</style>
