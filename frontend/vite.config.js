import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // Forward /chat, /sessions, /health to the FastAPI backend.
      // This avoids CORS issues during local development.
      "/chat":     { target: "http://localhost:8000", changeOrigin: true },
      "/sessions": { target: "http://localhost:8000", changeOrigin: true },
      "/health":   { target: "http://localhost:8000", changeOrigin: true },
    },
  },
});
