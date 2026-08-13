import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Simple dev server config. The backend (FastAPI) runs separately on
// :8000 with CORS wide open for local dev -- see backend/main.py.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
  },
});
