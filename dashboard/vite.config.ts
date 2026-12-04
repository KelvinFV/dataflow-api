import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const ambiente = loadEnv(mode, process.cwd(), '')
  const destinoApi = ambiente.DATAFLOW_API_PROXY_TARGET || 'http://localhost:8000'

  return {
    plugins: [react()],
    server: {
      proxy: {
        '/api': destinoApi,
        '/docs': destinoApi,
        '/openapi.json': destinoApi,
        '/health': destinoApi,
      },
    },
  }
})
