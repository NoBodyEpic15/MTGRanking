import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "");
  return {
    plugins: [react(), tailwindcss()],
    server: {
      port: 5173,
      proxy: {
        "/api": {
          target: env.VITE_API_BASE_URL || "http://localhost:8000",
          changeOrigin: true,
        },
      },
    },
    preview: {
      port: 4173,
      proxy: {
        "/api": {
          target: env.VITE_API_BASE_URL || "http://localhost:8000",
          changeOrigin: true,
        },
      },
    },
    build: {
      rolldownOptions: {
        output: {
          codeSplitting: {
            groups: [
              {
                name: "d3-vendor",
                test: /node_modules[\\/](d3-|victory-vendor|internmap)/,
              },
              {
                name: "charts-vendor",
                test: /node_modules[\\/]recharts/,
              },
              {
                name: "react-vendor",
                test: /node_modules[\\/](react|react-dom|scheduler)/,
              },
              {
                name: "icons-vendor",
                test: /node_modules[\\/]lucide-react/,
              },
            ],
          },
        },
      },
    },
  };
});
