import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    // Proxy per lo sviluppo locale (senza Docker)
    proxy: {
      '/api': {
        target: 'http://localhost:8002',
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
      '/ws': {
        target: 'ws://localhost:8002',
        ws: true,
      },
    },
  },
})
