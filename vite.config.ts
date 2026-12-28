import { defineConfig } from 'vite';
// Relative base keeps the build working on GitHub Pages project URLs, custom domains and local previews.
export default defineConfig({
  base: './',
  build: { target: 'es2022', chunkSizeWarningLimit: 2500, assetsInlineLimit: 0 },
  server: { host: true },
});
