import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({
  base: './', // GitHub Pages serves the site from a folder, not from the root
  plugins: [react()],
  test: { environment: 'jsdom' },
});
