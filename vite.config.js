import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  
  return {
    plugins: [vue()],
    define: {
      'import.meta.env.VITE_AI_API_URL': JSON.stringify(env.VITE_AI_API_URL || ''),
      'import.meta.env.VITE_AI_API_KEY': JSON.stringify(env.VITE_AI_API_KEY || ''),
      'import.meta.env.VITE_AI_MODE': JSON.stringify(env.VITE_AI_MODE || 'mock'),
      'import.meta.env.VITE_AI_MODEL': JSON.stringify(env.VITE_AI_MODEL || 'MiniMax-M2.5'),
      'import.meta.env.VITE_DECISION_API_URL': JSON.stringify(env.VITE_DECISION_API_URL || ''),
    },
    server: {
      proxy: {
        '/api': {
          target: 'http://localhost:8000',
          changeOrigin: true
        }
      }
    }
  }
})
