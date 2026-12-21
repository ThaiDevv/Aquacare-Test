import { defineConfig } from '@playwright/test';

const browserChannel = process.env.PW_CHANNEL || (process.env.CI ? undefined : 'chrome');
const headless = process.env.PW_HEADLESS === 'false' ? false : true;

export default defineConfig({
  testDir: './tests',
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: 0,
  workers: 1,
  timeout: 90_000,
  expect: {
    timeout: 10_000,
  },
  reporter: [
    ['list'],
    ['json', { outputFile: process.env.PW_JSON_REPORT || 'test-results/playwright-report.json' }],
  ],
  use: {
    viewport: { width: 1920, height: 1080 },
    headless,
    ...(browserChannel ? { channel: browserChannel } : {}),
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    actionTimeout: 15_000,
  },
  projects: [
    {
      name: 'unit',
      testMatch: /unit\/.*\.spec\.ts/,
    },
    {
      name: 'mock-ui',
      testMatch: /e2e\/mock-and-ui\.spec\.ts/,
    },
    {
      name: 'kong-integration',
      testMatch: /e2e\/kong-integration\.spec\.ts/,
    },
  ],
});
