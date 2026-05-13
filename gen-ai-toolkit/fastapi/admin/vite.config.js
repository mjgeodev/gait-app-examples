import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// https://vite.dev/config/
export default defineConfig({
  // base: '/', // Set base for GitHub Pages
  base: '/admin/', // Set for fastapi
  plugins: [react(), 'babel-plugin-react-compiler']
});
