import { fileURLToPath, URL } from 'node:url';

import vue from '@vitejs/plugin-vue';
import { defineConfig } from 'vitest/config';

// Development: the browser talks only to Vite (localhost:5173), which proxies /api to the
// backend, so there is one origin and no CORS (TECH_STACK.md §6). In every other environment
// the backend serves the built files from dist/ under its own security headers (SPEC.md §2.1).
export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: false },
    },
  },
  build: {
    // No inline scripts or styles in the output, so the strict CSP (SEC-6) holds.
    assetsInlineLimit: 0,
    sourcemap: false,
  },
  test: {
    environment: 'jsdom',
    include: ['tests/**/*.test.ts'],
    restoreMocks: true,
    coverage: {
      include: ['src/**'],
      exclude: ['src/api/schema.d.ts'],
      // Unit-test floor for the whole of src/ (TECH_STACK.md §7). Raise it, never lower it.
      thresholds: { lines: 80, statements: 80, functions: 80, branches: 80 },
    },
  },
});
