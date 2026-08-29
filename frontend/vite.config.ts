import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Override with VITE_BACKEND_URL when the backend is elsewhere.
const BACKEND = process.env.VITE_BACKEND_URL ?? "http://localhost:4300";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": { target: BACKEND, changeOrigin: true },
      "/ws": { target: BACKEND, ws: true },
    },
  },
});
