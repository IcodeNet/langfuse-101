import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
    testDir: './tests',
    timeout: 30_000,
    retries: 1,
    use: {
        // For UI tests, start the standalone Vite app before invoking `npm test`.
        // API tests require the optional evals API at PLAYWRIGHT_BACKEND_URL.
        baseURL: process.env.PLAYWRIGHT_BASE_URL || 'http://localhost:4273',
        headless: true,
        screenshot: 'only-on-failure',
        video: 'retain-on-failure',
    },
    projects: [
        {
            name: 'chromium',
            use: { ...devices['Desktop Chrome'] },
        },
    ],
    // webServer is intentionally omitted: start the app manually with `npm run dev`.
});
