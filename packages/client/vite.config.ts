import { defineConfig } from 'vite';

// Dev: client chạy ở 5173, /ws chuyển tiếp sang wrangler dev (8787) để thử multiplayer.
export default defineConfig({
  server: {
    port: 5173,
    proxy: { '/ws': { target: 'http://127.0.0.1:8787', ws: true } },
  },
  build: { target: 'es2022', outDir: 'dist', chunkSizeWarningLimit: 2000 },
});
