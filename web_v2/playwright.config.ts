import { defineConfig, devices } from "@playwright/test";

// End-to-end and accessibility tests. Run with `npm run e2e` (builds the app first).
// The servers are test-only (e2e/serve_test_app.py): no real Supabase, email or paid service is used.
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [["list"], ["json", { outputFile: "e2e-results/results.json" }]],
  outputDir: "e2e-results/artifacts",
  use: {
    baseURL: "http://127.0.0.1:8782",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], viewport: { width: 1280, height: 800 } } },
    { name: "mobile", use: { ...devices["Pixel 7"], viewport: { width: 375, height: 812 } } },
  ],
  webServer: {
    command: "../.venv/bin/python e2e/serve_test_app.py",
    url: "http://127.0.0.1:8782/v2/api/health",
    reuseExistingServer: false,
    timeout: 60_000,
  },
});
