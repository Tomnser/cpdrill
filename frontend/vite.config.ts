/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const API = "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: { "/api": API },
  },
  preview: { host: "127.0.0.1" },
  build: { chunkSizeWarningLimit: 8000 },
  test: { include: ["src/**/*.test.ts"] },
});
