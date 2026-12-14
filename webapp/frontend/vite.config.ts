import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// The browser only talks to the FastAPI review service. In development the
// proxy forwards /api to the local backend so the front end can be run with
// `npm run dev` alone. In production the backend serves the built files.
const API_TARGET = process.env.VITE_API_TARGET || 'http://127.0.0.1:8000'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      '/api': {
        target: API_TARGET,
        changeOrigin: true,
        // The live camera uses a WebSocket at /api/live/stream. Without `ws`
        // the dev server would reject the upgrade and the live page would
        // report the pose service as unavailable.
        ws: true,
      },
    },
  },
})
