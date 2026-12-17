import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev: the API runs on 8600 (uvicorn); Vite proxies /api so the browser sees one origin.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": "http://127.0.0.1:8600" } },
  build: { outDir: "dist", sourcemap: false },
});
