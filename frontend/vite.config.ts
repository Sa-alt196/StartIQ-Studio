/// <reference types="node" />
import { defineConfig } from 'vite';
export default defineConfig({server: {
  host: 'localhost', port: 5173, strictPort: true,
  proxy: {
    '/api/services/fast': {target: 'http://127.0.0.1:8001', rewrite: p => p.replace(/^\/api\/services\/fast/, '')},
    '/api/services/flask': {target: 'http://127.0.0.1:8002', rewrite: p => p.replace(/^\/api\/services\/flask/, '')},
    ...(process.env.STARTIQ_MODULE4 === '1' ? {
      '/api/recommend/': {target: 'http://127.0.0.1:8001', rewrite: p => p.replace(/^\/api\/recommend\//, '/recommend')}
    } : {}),
    '/api': 'http://127.0.0.1:8000'
  }
}});

