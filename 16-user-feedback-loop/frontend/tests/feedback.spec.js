/**
 * Playwright tests for the Langfuse user-feedback loop lesson.
 *
 * Two test categories:
 *
 * 1. API tests  — use Playwright's `request` fixture (no browser required).
 *    These run in any CI environment regardless of whether a browser is installed.
 *    Start the backend first: `uv run python -m uvicorn main:app --port 8000`
 *
 * 2. UI tests   — full browser simulation requiring a running frontend.
 *    Start both servers first:
 *      backend:  `uv run python -m uvicorn main:app --port 8000`
 *      frontend: `npm run dev`         (in the frontend/ directory)
 *    Then run:   `npx playwright test`
 */

import { test, expect } from '@playwright/test';

const BACKEND = process.env.PLAYWRIGHT_BACKEND_URL || 'http://localhost:8000';

async function expectTooltipFullyVisible(page) {
    const tooltip = page.getByRole('tooltip');
    await expect(tooltip).toBeVisible();

    const box = await tooltip.boundingBox();
    const viewport = page.viewportSize();
    expect(box).not.toBeNull();
    expect(viewport).not.toBeNull();

    expect(box.x).toBeGreaterThanOrEqual(0);
    expect(box.y).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width).toBeLessThanOrEqual(viewport.width);
    expect(box.y + box.height).toBeLessThanOrEqual(viewport.height);

    const computed = await tooltip.evaluate((node) => {
        const style = window.getComputedStyle(node);
        return {
            zIndex: Number.parseInt(style.zIndex, 10),
            scrollWidth: node.scrollWidth,
            clientWidth: node.clientWidth,
            overflowX: style.overflowX,
            overflowY: style.overflowY,
        };
    });

    expect(computed.zIndex).toBeGreaterThan(1_000_000);
    expect(computed.scrollWidth).toBeLessThanOrEqual(computed.clientWidth + 1);
    expect(computed.overflowX).not.toBe('hidden');
    expect(computed.overflowY).not.toBe('hidden');
}

// ─────────────────────────────────────────────────────────────────────────────
// SECTION 1: API-level tests (no browser needed)
// ─────────────────────────────────────────────────────────────────────────────

test.describe('API: /chat endpoint', () => {
    test('returns a reply and a trace_id', async ({ request }) => {
        const res = await request.post(`${BACKEND}/chat`, {
            data: { message: 'How do I reset my password?' },
        });

        expect(res.status()).toBe(200);
        const body = await res.json();

        // Must return both fields
        expect(body).toHaveProperty('reply');
        expect(body).toHaveProperty('trace_id');

        // reply should be a non-empty string
        expect(typeof body.reply).toBe('string');
        expect(body.reply.length).toBeGreaterThan(0);

        // Langfuse v4 trace IDs are 32-char hex strings (OTEL format, not UUID).
        expect(body.trace_id).toMatch(/^[0-9a-f]{32}$/i);
    });
});

test.describe('API: /feedback endpoint', () => {
    test('accepts thumbs-up score (value=1)', async ({ request }) => {
        // First get a valid trace_id from /chat
        const chatRes = await request.post(`${BACKEND}/chat`, {
            data: { message: 'Test message for thumbs-up' },
        });
        const { trace_id } = await chatRes.json();

        // Submit positive feedback
        const res = await request.post(`${BACKEND}/feedback`, {
            data: { trace_id, value: 1, comment: 'Playwright: thumbs up test' },
        });

        expect(res.status()).toBe(200);
        expect(await res.json()).toMatchObject({ status: 'success' });
    });

    test('accepts thumbs-down score (value=0)', async ({ request }) => {
        const chatRes = await request.post(`${BACKEND}/chat`, {
            data: { message: 'Test message for thumbs-down' },
        });
        const { trace_id } = await chatRes.json();

        const res = await request.post(`${BACKEND}/feedback`, {
            data: { trace_id, value: 0, comment: 'Playwright: thumbs down test' },
        });

        expect(res.status()).toBe(200);
        expect(await res.json()).toMatchObject({ status: 'success' });
    });

    test('rejects feedback with a missing trace_id', async ({ request }) => {
        const res = await request.post(`${BACKEND}/feedback`, {
            data: { value: 1 },
        });
        // FastAPI returns 422 for missing required fields
        expect(res.status()).toBe(422);
    });
});

// ─────────────────────────────────────────────────────────────────────────────
// SECTION 2: Full UI tests (browser required + both servers running)
// ─────────────────────────────────────────────────────────────────────────────

test.describe('UI: full user feedback flow', () => {
    test('feedback loop explains each glossary term once per tab', async ({ page }) => {
        await page.goto('/?embed=feedback-loop');

        await expect(page.getByRole('heading', { level: 1, name: 'From production traces to production changes' })).toBeVisible();
        await page.getByRole('button', { name: '4. Human Queue' }).click();
        await expect(page.getByRole('heading', { name: 'Human evaluation queue: where reviewed judgement enters' })).toBeVisible();

        const wrappedTerms = await page.locator('.feedback-loop-content .readme-term').evaluateAll((nodes) => nodes.map((node) => {
            const textNode = Array.from(node.childNodes).find((child) => child.nodeType === Node.TEXT_NODE);
            return textNode?.textContent?.trim() || '';
        }));

        const lowerTerms = wrappedTerms.map((term) => term.toLowerCase());
        const countWrapped = (term) => lowerTerms.filter((wrappedTerm) => wrappedTerm === term).length;

        expect(countWrapped('traces')).toBe(1);
        expect(countWrapped('scores')).toBe(1);
        expect(countWrapped('guardrail')).toBe(1);
        expect(countWrapped('evaluator')).toBeLessThanOrEqual(1);
        expect(countWrapped('evaluators')).toBeLessThanOrEqual(1);
        expect(countWrapped('evaluator') + countWrapped('evaluators')).toBe(1);

        const traceTerm = page.locator('.feedback-loop-content .readme-term').filter({ hasText: /^traces/ }).first();
        await traceTerm.hover();
        await expect(page.getByRole('tooltip')).toHaveText(/A trace is the complete recorded execution/);
        await expectTooltipFullyVisible(page);
    });

    test('glossary tooltip stays fully visible in a normal viewport', async ({ page }) => {
        await page.setViewportSize({ width: 1100, height: 720 });
        await page.goto('/?embed=feedback-loop');
        await page.getByRole('button', { name: '4. Human Queue' }).click();

        const scoreTerm = page.locator('.feedback-loop-content .readme-term').filter({ hasText: /scores/i }).first();
        await scoreTerm.hover();

        await expect(page.getByRole('tooltip')).toHaveText(/A score is a quality signal/);
        await expectTooltipFullyVisible(page);
    });

    test('glossary tooltip prevents left-edge cropping', async ({ page }) => {
        await page.setViewportSize({ width: 430, height: 720 });
        await page.goto('/?embed=feedback-loop');

        const traceTerm = page.locator('.feedback-loop-content .readme-term').filter({ hasText: /^trace/ }).first();
        await traceTerm.hover();

        await expect(page.getByRole('tooltip')).toHaveText(/A trace is the complete recorded execution/);
        await expectTooltipFullyVisible(page);
    });

    test('glossary tooltip flips below near the top edge', async ({ page }) => {
        await page.setViewportSize({ width: 900, height: 360 });
        await page.goto('/?embed=feedback-loop');
        await page.getByRole('button', { name: '4. Human Queue' }).click();

        const term = page.locator('.feedback-loop-content .readme-term').filter({ hasText: /scores/i }).first();
        await term.evaluate((node) => {
            const scroller = node.closest('.feedback-loop-content');
            if (scroller) scroller.scrollTop += node.getBoundingClientRect().top - 24;
            window.scrollBy(0, node.getBoundingClientRect().top - 24);
        });
        await expect.poll(async () => {
            const box = await term.boundingBox();
            return box?.y ?? 999;
        }).toBeLessThan(50);
        await term.dispatchEvent('mouseover');

        const tooltip = page.getByRole('tooltip');
        await expect(tooltip).toHaveClass(/viewport-tooltip--bottom/);
        await expectTooltipFullyVisible(page);

        const termBox = await term.boundingBox();
        const tooltipBox = await tooltip.boundingBox();
        expect(tooltipBox.y).toBeGreaterThanOrEqual(termBox.y + termBox.height);
    });

    test('README glossary tooltip uses viewport portal', async ({ page }) => {
        await page.setViewportSize({ width: 1100, height: 720 });
        await page.goto('/');
        await page.getByRole('button', { name: 'README' }).click();

        const readmeTerm = page.locator('.readme-markdown .readme-term').first();
        await readmeTerm.hover();

        await expect(page.getByRole('tooltip')).toBeVisible();
        await expectTooltipFullyVisible(page);
        await expect(readmeTerm.locator('.readme-term__tooltip')).toHaveCount(0);
    });

    test('user asks a question and receives a reply', async ({ page }) => {
        await page.goto('/');

        // Type a question into the input
        await page.getByPlaceholder('e.g. What is the returns window for unused items?').fill('What is my store credit balance?');
        await page.getByRole('button', { name: 'Ask' }).click();

        // The agent reply card must appear
        const card = page.locator('.response-card');
        await expect(card).toBeVisible({ timeout: 10_000 });
        await expect(card.locator('p').nth(1)).not.toBeEmpty();
    });

    test('user clicks thumbs-up and sees confirmation', async ({ page }) => {
        await page.goto('/');

        await page.getByPlaceholder('e.g. What is the returns window for unused items?').fill('How do I cancel my subscription?');
        await page.getByRole('button', { name: 'Ask' }).click();

        // Wait for the feedback buttons to appear
        await expect(page.getByRole('button', { name: 'Helpful', exact: true })).toBeVisible({ timeout: 10_000 });

        // Click thumbs-up
        await page.getByRole('button', { name: 'Helpful', exact: true }).click();

        // Confirmation message should replace the buttons
        await expect(page.getByText('Feedback recorded in Langfuse')).toBeVisible();

        // Feedback buttons should be gone
        await expect(page.getByRole('button', { name: 'Helpful', exact: true })).not.toBeVisible();
    });

    test('user clicks thumbs-down and sees confirmation', async ({ page }) => {
        await page.goto('/');

        await page.getByPlaceholder('e.g. What is the returns window for unused items?').fill('I need a refund');
        await page.getByRole('button', { name: 'Ask' }).click();

        await expect(page.getByRole('button', { name: 'Not Helpful', exact: true })).toBeVisible({ timeout: 10_000 });
        await page.getByRole('button', { name: 'Not Helpful', exact: true }).click();

        await expect(page.getByText('Feedback recorded in Langfuse')).toBeVisible();
    });

    test('trace_id is shown in the UI', async ({ page }) => {
        await page.goto('/');

        await page.getByPlaceholder('e.g. What is the returns window for unused items?').fill('trace id visibility test');
        await page.getByRole('button', { name: 'Ask' }).click();

        const card = page.locator('.response-card');
        await expect(card).toBeVisible({ timeout: 10_000 });

        // The trace ID shown in the UI must match Langfuse v4's OTEL trace ID format.
        const traceText = await card.getByText(/Trace ID:/).textContent({ timeout: 10_000 });
        expect(traceText).toMatch(/Trace ID: [0-9a-f]{32}/i);
    });
});
