import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // In production the SPA and the API share one origin behind Traefik. Proxying
    // /api in dev keeps that true locally, so cookies and CORS behave the same.
    proxy: {
      '/api': {
        target: process.env.VITE_DEV_API ?? 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
    chunkSizeWarningLimit: 1200,
  },
})
