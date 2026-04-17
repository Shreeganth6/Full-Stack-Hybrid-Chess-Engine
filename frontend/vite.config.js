import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // Proxy API calls to FastAPI backend during development
    proxy: {
      '/next-move':   { target: 'http://localhost:8000', changeOrigin: true },
      '/validate-move': { target: 'http://localhost:8000', changeOrigin: true },
      '/health':      { target: 'http://localhost:8000', changeOrigin: true },
      '/opening-book': { target: 'http://localhost:8000', changeOrigin: true },
    },
  },
})
