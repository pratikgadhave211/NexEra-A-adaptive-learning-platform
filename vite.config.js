import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api/nexera': 'http://localhost:8000',
      '/api': 'http://localhost:3000',
      '/health': 'http://localhost:3000',
    },
  },
})
