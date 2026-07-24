import { defineConfig } from "@playwright/test";

/** Phase 5.1 WS5 — E2E config. Runs against an already-running stack (API :8000, client :3001). */
export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,        // serial: shared backend + external LLM quota
  workers: 1,
  retries: 0,
  reporter: [["list"]],
  use: { baseURL: process.env.E2E_APP ?? "http://localhost:3001", trace: "off" },
});
