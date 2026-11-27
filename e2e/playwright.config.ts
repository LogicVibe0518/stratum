import { defineConfig, devices } from "@playwright/test";

/**
 * Stratum's end-to-end tests: the real app in real browsers, against a running server.
 *
 * STRATUM_URL picks the server (the live demo by default). The demo allows 10 sign-ins
 * per address per 10 minutes, so a run signs in once per browser in `setup` and every
 * test reuses that session; each browser is its own demo visitor, with its own copies of
 * the posts, so browsers never edit the same poster at once.
 */
const baseURL = process.env.STRATUM_URL ?? "https://stratum-production-d7bd.up.railway.app";
const CI = Boolean(process.env.CI);

export default defineConfig({
  testDir: "./tests",
  timeout: 60_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: CI ? 2 : 1,
  retries: CI ? 1 : 0,
  forbidOnly: CI,
  reporter: CI ? [["list"], ["html", { open: "never" }]] : [["list"]],
  use: {
    baseURL,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
  projects: [
    { name: "setup", testMatch: /demo\.setup\.ts/ },
    { name: "api", testDir: "./tests/api" },
    {
      name: "chromium",
      testDir: "./tests/ui",
      use: { ...devices["Desktop Chrome"], storageState: ".auth/demo-chromium.json" },
      dependencies: ["setup"],
    },
    {
      name: "firefox",
      testDir: "./tests/ui",
      use: { ...devices["Desktop Firefox"], storageState: ".auth/demo-firefox.json" },
      dependencies: ["setup"],
    },
    {
      name: "webkit",
      testDir: "./tests/ui",
      use: { ...devices["Desktop Safari"], storageState: ".auth/demo-webkit.json" },
      dependencies: ["setup"],
    },
  ],
});
