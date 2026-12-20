import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  timeout: 30_000,
  retries: process.env.CI ? 2 : 0,
  reporter: [["list"], ["html", { outputFolder: "tests/e2e/report", open: "never" }]],
  use: {
    baseURL: "http://localhost:5173",
    trace: "on-first-retry",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  // Optionally auto-start the dev server:
  // webServer: {
  //   command: "npm run dev",
  //   cwd: "admin-dashboard",
  //   url: "http://localhost:5173",
  //   reuseExistingServer: !process.env.CI,
  // },
});
