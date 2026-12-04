import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  use: {
    baseURL: process.env.PLAYWRIGHT_BASE_URL || "http://127.0.0.1:8000",
    trace: "retain-on-failure",
  },
  webServer: process.env.PLAYWRIGHT_BASE_URL
    ? undefined
    : {
        command:
          "cd ../.. && PYTHONPATH=build:. MAX_SESSIONS=16 python3 -m uvicorn services.gateway.app:app --host 127.0.0.1 --port 8000 --no-access-log",
        url: "http://127.0.0.1:8000/api/ready",
        reuseExistingServer: false,
      },
});
