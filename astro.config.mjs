import { defineConfig } from 'astro/config';

// https://astro.build/config
export default defineConfig({
  output: 'static',
  // Configure base for GitHub Pages compatibility (can be overridden via environment or repo name)
  base: process.env.BASE_PATH || '',
  build: {
    format: 'directory'
  }
});
