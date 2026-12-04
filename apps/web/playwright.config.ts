import { defineConfig } from "@playwright/test";
import path from "node:path";
import os from "node:os";

export default defineConfig({
  testDir: "./tests",
  testMatch: "**/*.spec.ts",
  timeout: 90_000,
  expect: { timeout: 12_000 },
  workers: 1,
  reporter: "list",
  outputDir: path.join(os.tmpdir(), "interviewiq-browser-results"),
  use: {
    baseURL: process.env.PLAYWRIGHT_BASE_URL || "http://localhost:3000",
    browserName: "chromium",
    channel: process.env.CHROME_PATH ? undefined : "chromium",
    actionTimeout: 15_000,
    launchOptions: {
      executablePath: process.env.CHROME_PATH,
      args: [
        "--use-fake-device-for-media-stream",
        "--use-fake-ui-for-media-stream",
      ],
    },
    trace: "off",
    screenshot: "off",
    video: "off",
  },
});
