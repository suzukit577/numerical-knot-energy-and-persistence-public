// 開発サーバーも loopback に限定し、本番は FastAPI から同一 origin で配信する
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({
  plugins: [react()],
  server: { host: "127.0.0.1", proxy: { "/api": "http://127.0.0.1:8501" } },
});
