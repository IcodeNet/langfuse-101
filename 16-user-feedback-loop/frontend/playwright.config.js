import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
    testDir: './tests',
    timeout: 30_000,
    retries: 1,
    use: {
        // For UI tests, both the backend (port 8000) and frontend (port 4173) must
        // already be running before you invoke `npm test`.
        // For API tests only (npm run test:api), only the backend is needed.
        baseURL: process.env.PLAYWRIGHT_BASE_URL || 'http://localhost:4173',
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
    // webServer is intentionally omitted: Node 18 cannot run Vite 8.
    // Start servers manually before running tests:
    //   backend:  cd backend && uv run python -m uvicorn main:app --port 8000
    //   frontend: cd frontend && npm run dev        (Node 20+ required, port 4173)
});
