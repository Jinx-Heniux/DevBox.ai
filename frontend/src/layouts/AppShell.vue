<script setup lang="ts">
// Sidebar layout (FR-1, SPEC.md §6.3). Below 768 px the sidebar becomes a top bar with a menu
// button (UX-7). The Provider and Admin groups arrive with sign-in (M0 step 7); "My instances"
// stays hidden until M2 (D-9).
import { ref, watch } from 'vue';
import { RouterLink, useRoute } from 'vue-router';

const route = useRoute();
const menuOpen = ref(false);

watch(
  () => route.fullPath,
  () => {
    menuOpen.value = false;
  },
);

interface NavItem {
  to: string;
  label: string;
  icon: string;
  /** Route names that count as this item, for aria-current. */
  matches: string[];
}

const browse: NavItem[] = [
  { to: '/', label: 'Home', icon: 'home', matches: ['home'] },
  { to: '/apps', label: 'Marketplace', icon: 'grid', matches: ['marketplace', 'app-detail'] },
  { to: '/categories', label: 'Categories', icon: 'folder', matches: ['categories'] },
];

function isCurrent(item: NavItem): boolean {
  return item.matches.includes(String(route.name ?? ''));
}
</script>

<template>
  <a class="skip-link" href="#main">Skip to content</a>
  <div class="shell">
    <header class="panel sidebar" :class="{ 'menu-open': menuOpen }">
      <div class="sidebar-top">
        <div>
          <RouterLink to="/" class="wordmark">DevBox<span class="dot">.</span>ai</RouterLink>
          <p class="tagline">Open-source apps, ready to run</p>
        </div>
        <button
          type="button"
          class="btn btn-quiet menu-btn"
          aria-controls="site-nav"
          :aria-expanded="menuOpen"
          @click="menuOpen = !menuOpen"
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            aria-hidden="true"
          >
            <path v-if="menuOpen" d="M6 6l12 12M18 6 6 18" />
            <path v-else d="M4 6h16M4 12h16M4 18h16" />
          </svg>
          <span class="visually-hidden">Menu</span>
        </button>
      </div>
      <nav id="site-nav" class="site-nav" aria-label="Site">
        <div class="nav-group">
          <h2 id="nav-browse">Browse</h2>
          <ul aria-labelledby="nav-browse">
            <li v-for="item in browse" :key="item.to">
              <RouterLink :to="item.to" :aria-current="isCurrent(item) ? 'page' : undefined">
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  aria-hidden="true"
                >
                  <path
                    v-if="item.icon === 'home'"
                    d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"
                  />
                  <template v-else-if="item.icon === 'grid'">
                    <rect x="3" y="3" width="7" height="7" rx="1.5" />
                    <rect x="14" y="3" width="7" height="7" rx="1.5" />
                    <rect x="3" y="14" width="7" height="7" rx="1.5" />
                    <rect x="14" y="14" width="7" height="7" rx="1.5" />
                  </template>
                  <path
                    v-else
                    d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"
                  />
                </svg>
                {{ item.label }}
              </RouterLink>
            </li>
          </ul>
        </div>
      </nav>
    </header>

    <main id="main" class="panel main" tabindex="-1">
      <slot />
    </main>
  </div>
</template>

<style>
.skip-link {
  position: absolute;
  left: var(--space-4);
  top: -64px;
  z-index: 10;
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-small);
  background: var(--panel);
  color: var(--info);
  font-weight: 600;
}

.skip-link:focus {
  top: var(--space-4);
}

.shell {
  display: grid;
  grid-template-columns: 264px minmax(0, 1fr);
  gap: var(--space-4);
  padding: var(--space-4);
  min-height: 100vh;
  align-items: start;
}

.sidebar {
  position: sticky;
  top: var(--space-4);
  padding: var(--space-5) var(--space-4);
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
  min-height: calc(100vh - 32px);
}

.sidebar-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-3);
}

.wordmark {
  display: inline-block;
  padding: 0 var(--space-2);
  font-size: 1.5rem;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--ink);
  text-decoration: none;
}

.wordmark .dot {
  color: var(--primary-text);
}

.tagline {
  padding: 0 var(--space-2);
  font-family: var(--font-serif);
  font-style: italic;
  font-size: 1.125rem;
  color: var(--ink-muted);
}

.site-nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}

.nav-group h2 {
  padding: 0 var(--space-2);
  margin-bottom: var(--space-1);
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--ink-muted);
}

.nav-group ul {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-group a {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 40px;
  padding: var(--space-2);
  border-radius: var(--radius-small);
  color: var(--ink);
  text-decoration: none;
}

.nav-group a:hover {
  background: var(--bg);
}

/* Active item: tint plus weight, so it is not colour alone (§6.3, UX-8) */
.nav-group a[aria-current='page'] {
  background: color-mix(in srgb, var(--primary) 16%, transparent);
  font-weight: 600;
}

.nav-group svg {
  width: 20px;
  height: 20px;
  flex: none;
}

.main {
  padding: var(--space-6);
  min-width: 0;
}

.main:focus {
  outline: none;
}

.menu-btn {
  display: none;
  min-width: 44px;
  padding: 10px;
}

.menu-btn svg {
  width: 22px;
  height: 22px;
}

@media (width <= 767px) {
  .shell {
    grid-template-columns: minmax(0, 1fr);
  }

  .sidebar {
    position: static;
    min-height: 0;
    padding: var(--space-3) var(--space-4);
    gap: var(--space-3);
  }

  .tagline {
    display: none;
  }

  .menu-btn {
    display: inline-flex;
  }

  .site-nav {
    display: none;
  }

  .sidebar.menu-open .site-nav {
    display: flex;
  }

  .main {
    padding: var(--space-4);
  }
}
</style>
