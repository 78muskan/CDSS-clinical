import { defineConfig, devices } from "@playwright/test";

export default defineConfig({

  testDir: "./e2e",

  fullyParallel: false,

  workers: 1,

  retries: 0,

  timeout: 30000,

  reporter: [
    ["list"],
    ["html", { open: "never" }]
  ],

  use: {

    baseURL: "http://127.0.0.1:5174",

    trace: "retain-on-failure",

    screenshot: "only-on-failure",

    ...devices["Desktop Chrome"]

  },

  webServer: {

    command:
      "npm run dev -- --port 5174 --host 127.0.0.1",

    url: "http://127.0.0.1:5174",

    reuseExistingServer: false,

    timeout: 60000

  }

});
