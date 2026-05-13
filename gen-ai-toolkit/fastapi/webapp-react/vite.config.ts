import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// https://vite.dev/config/
export default defineConfig({
  // base: '/', // Set base for GitHub Pages
  base: '/webapp-react/', // Set for fastapi
  plugins: [react()]
});
