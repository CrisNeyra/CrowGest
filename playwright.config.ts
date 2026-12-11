import { defineConfig, devices } from '@playwright/test';

const API_URL = process.env.E2E_API_URL || 'http://localhost:8000';
const WEB_URL = process.env.E2E_WEB_URL || 'http://localhost:4173';

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  workers: 1,
  reporter: 'list',
  use: {
    baseURL: WEB_URL,
    trace: 'on-first-retry',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
  webServer: process.env.E2E_SKIP_SERVERS
    ? undefined
    : [
        {
          command: 'node scripts/start-e2e-api.mjs',
          url: `${API_URL}/api/v1/health`,
          reuseExistingServer: !process.env.CI,
          env: {
            ENVIRONMENT: 'test',
            AUTH_DISABLED: 'true',
            AFIP_MODE: 'simulated',
            DATABASE_URL: 'sqlite+pysqlite:///:memory:',
          },
        },
        {
          command:
            'npm run build && npx vite preview --host 127.0.0.1 --port 4173',
          url: WEB_URL,
          timeout: 180_000,
          reuseExistingServer: !process.env.CI,
          env: {
            VITE_API_URL: API_URL,
            VITE_DATA_SOURCE: 'api',
            VITE_ENABLE_DEMO_ACCESS: 'true',
            VITE_E2E_DEMO: 'true',
            VITE_DEMO_EMAIL: 'demo@crowgest.local',
            VITE_DEMO_PASSWORD: 'demo-local',
            VITE_DEMO_TOKEN: 'crowgest-demo-dev',
          },
        },
      ],
});
