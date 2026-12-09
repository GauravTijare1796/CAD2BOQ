import { mergeConfig } from 'vite';
import base from './vite.config';

// Manual review only: the companion smoke script owns disposable backend storage.
export default mergeConfig(base, {
  server: {
    host: '127.0.0.1', port: 5174, strictPort: true,
    proxy: { '/api': { target: 'http://127.0.0.1:8014', changeOrigin: true } },
  },
});
