import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

const nodeModules = (name: string) => fileURLToPath(new URL(`./node_modules/${name}`, import.meta.url));

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    include: [
      "src/**/*.{test,spec}.{ts,tsx}",
    ],
    alias: {
      react: nodeModules("react"),
      "react-dom": nodeModules("react-dom"),
      "react-router-dom": nodeModules("react-router-dom"),
      vitest: nodeModules("vitest"),
      "@testing-library/react": nodeModules("@testing-library/react"),
    },
  },
});
