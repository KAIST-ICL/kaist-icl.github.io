// @ts-check
import { defineConfig } from 'astro/config';

import tailwindcss from '@tailwindcss/vite';

// PREVIEW_BASE lets the private preview live under a sub-path, e.g. /icl-preview-20261027.
// Production (GitHub Pages with the custom domain) uses the root path.
const base = process.env.PREVIEW_BASE || '/';

// https://astro.build/config
export default defineConfig({
  site: 'https://wooyoun.kaist.ac.kr',
  base,
  compressHTML: true,
  // Client-side navigation: prefetch links on hover (nav links on viewport, see Nav.astro).
  prefetch: { prefetchAll: true, defaultStrategy: 'hover' },
  vite: {
    plugins: [tailwindcss()]
  }
});
