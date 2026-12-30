// Routes from SPEC.md §14.1 that exist in M0 step 6. Every view has a URL; filters and paging
// live in the query string (UX-2). The "signed in" guards of §14.1 arrive with the provider pages
// (M0 step 8); the server authorises every request regardless (SEC-8).
import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router';

export const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'home',
    component: () => import('@/pages/HomePage.vue'),
    meta: { title: 'DevBox.ai' },
  },
  {
    path: '/categories',
    name: 'categories',
    component: () => import('@/pages/CategoriesPage.vue'),
    meta: { title: 'Categories' },
  },
  {
    // Alias of /apps?category=:id (SPEC.md §14.1). Redirecting keeps one URL per view.
    path: '/categories/:id',
    redirect: (to) => ({ path: '/apps', query: { category: String(to.params.id) } }),
  },
  {
    path: '/apps',
    name: 'marketplace',
    component: () => import('@/pages/MarketplacePage.vue'),
    meta: { title: 'Marketplace' },
  },
  {
    path: '/apps/:slug',
    name: 'app-detail',
    component: () => import('@/pages/AppDetailPage.vue'),
    props: true,
    meta: { title: 'App' },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/pages/NotFoundPage.vue'),
    meta: { title: 'Page not found' },
  },
];

export const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, saved) {
    if (saved) return saved;
    if (to.path !== from.path) return { top: 0 };
    return false;
  },
});

router.afterEach((to, from) => {
  const title = String(to.meta.title ?? 'DevBox.ai');
  document.title = title === 'DevBox.ai' ? title : `${title} · DevBox.ai`;
  // Move focus to the main area on page changes, so keyboard and screen-reader users start at
  // the new content (UX-6). Query-only changes (filters, paging) keep focus where it is.
  if (from.matched.length > 0 && to.path !== from.path) {
    requestAnimationFrame(() => document.getElementById('main')?.focus({ preventScroll: true }));
  }
});
