/**
 * Playwright tests for the standalone 98-Evals feedback loop.
 *
 * Two test categories:
 *
 * 1. API tests  — use Playwright's `request` fixture and require
 *    PLAYWRIGHT_BACKEND_URL to point at the optional evals API.
 *
 * 2. UI tests   — full browser simulation requiring the standalone Vite app.
 *    Start it with `npm run dev`, then run `npx playwright test`.
 */

import { test, expect } from '@playwright/test';

const BACKEND = process.env.PLAYWRIGHT_BACKEND_URL;
const HAS_BACKEND = Boolean(BACKEND);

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
    test.skip(!HAS_BACKEND, 'Set PLAYWRIGHT_BACKEND_URL to run optional API tests.');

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
    test.skip(!HAS_BACKEND, 'Set PLAYWRIGHT_BACKEND_URL to run optional API tests.');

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
        // The optional evals API returns 422 for missing required fields.
        expect(res.status()).toBe(422);
    });
});

// ─────────────────────────────────────────────────────────────────────────────
// SECTION 2: Full UI tests (browser required + both servers running)
// ─────────────────────────────────────────────────────────────────────────────

test.describe('UI: full user feedback flow', () => {
    test('feedback loop explains each glossary term once per tab', async ({ page }) => {
        await page.goto('/?embed=feedback-loop');

        await expect(page.getByRole('heading', { name: 'From production traces to production changes' })).toBeVisible();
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
            if (scroller) scroller.scrollTop += node.getBoundingClientRect().top - 36;
            window.scrollBy(0, node.getBoundingClientRect().top - 36);
        });
        await expect.poll(async () => {
            const box = await term.boundingBox();
            return box?.y ?? 999;
        }).toBeLessThan(90);
        await term.dispatchEvent('mouseover');

        const tooltip = page.getByRole('tooltip');
        await expect(tooltip).toHaveClass(/viewport-tooltip--bottom/);
        await expectTooltipFullyVisible(page);

        const termBox = await term.boundingBox();
        const tooltipBox = await tooltip.boundingBox();
        expect(tooltipBox.y).toBeGreaterThanOrEqual(termBox.y + termBox.height);
    });

    test('overview sections render as one tabbed fold at a time', async ({ page }) => {
        await page.goto('/?embed=feedback-loop');

        const overviewTabs = page.locator('.feedback-loop-overview-tabs');
        await expect(overviewTabs.getByRole('button', { name: 'Frame', exact: true })).toHaveClass(/feedback-loop-overview-tab--active/);
        await expect(page.getByLabel('Executive intro cards')).toBeVisible();
        await expect(page.getByText('Live vs offline evals', { exact: true })).toHaveCount(0);

        await overviewTabs.getByRole('button', { name: 'People', exact: true }).click();
        await expect(overviewTabs.getByRole('button', { name: 'People', exact: true })).toHaveClass(/feedback-loop-overview-tab--active/);
        await expect(page.getByText('Who does what', { exact: true })).toBeVisible();
        await expect(page.getByLabel('Executive intro cards')).toHaveCount(0);

        await overviewTabs.getByRole('button', { name: 'Sources', exact: true }).click();
        await expect(page.getByText('Score sources', { exact: true })).toBeVisible();
        await expect(page.getByText('Who does what', { exact: true })).toHaveCount(0);

        await page.getByRole('button', { name: '1. Capture' }).click();
        await page.getByRole('button', { name: 'Start Here' }).click();
        await expect(overviewTabs.getByRole('button', { name: 'Frame', exact: true })).toHaveClass(/feedback-loop-overview-tab--active/);
    });

    test('overview section list navigates one selected section at a time', async ({ page }) => {
        await page.goto('/?embed=feedback-loop');
        await expect(page.locator('body')).toHaveCSS('margin-top', '0px');

        const overviewTabs = page.locator('.feedback-loop-overview-tabs');
        await overviewTabs.getByRole('button', { name: 'Sections', exact: true }).click();

        const selectedSection = page.locator('.feedback-loop-step-card--selected');
        await expect(page.locator('.feedback-loop-step-card')).toHaveCount(1);
        await expect(page.locator('.feedback-loop-step-nav__item')).toHaveCount(8);
        const navFitsWithoutHorizontalScroll = await page.locator('.feedback-loop-step-nav').evaluate((nav) => nav.scrollWidth <= nav.clientWidth + 1);
        expect(navFitsWithoutHorizontalScroll).toBe(true);
        await expect(selectedSection.getByRole('heading', { name: 'Production capture: traces, observations, generations' })).toBeVisible();
        await expect(selectedSection.getByText('Scores and question analysis: flag what needs attention')).toHaveCount(0);
        await expect(page.locator('.feedback-loop-step-nav__item--active')).toContainText('Capture');
        await expect(page.getByRole('button', { name: 'Previous' })).toBeDisabled();

        await page.getByRole('button', { name: 'Next' }).click();
        await expect(selectedSection.getByRole('heading', { name: 'Scores and question analysis: flag what needs attention' })).toBeVisible();
        await expect(selectedSection.getByText('Production capture: traces, observations, generations')).toHaveCount(0);
        await expect(page.locator('.feedback-loop-step-nav__item--active')).toContainText('Score');

        await page.getByRole('button', { name: '4 Queue' }).click();
        await expect(selectedSection.getByRole('heading', { name: 'Human evaluation queue: where reviewed judgment enters' })).toBeVisible();
        await expect(page.locator('.feedback-loop-step-nav__item--active')).toContainText('Queue');
    });

    test('feedback loop image and nav show the full review-to-release process', async ({ page }) => {
        await page.goto('/?embed=feedback-loop');
        await page.locator('.feedback-loop-overview-tabs').getByRole('button', { name: 'Loop', exact: true }).click();

        const flow = page.locator('.feedback-loop-flow');
        await expect(flow.getByText('Trace', { exact: true })).toBeVisible();
        await expect(flow.getByText('capture', { exact: true })).toBeVisible();
        await expect(flow.getByText('Score', { exact: true })).toBeVisible();
        await expect(flow.getByText('flag', { exact: true })).toBeVisible();
        await expect(flow.getByText('Runtime evaluator', { exact: true })).toBeVisible();
        await expect(flow.getByText('route', { exact: true })).toBeVisible();
        await expect(flow.getByText('Queue', { exact: true })).toBeVisible();
        await expect(flow.getByText('review', { exact: true })).toBeVisible();
        await expect(flow.getByText('Dataset candidate', { exact: true })).toBeVisible();
        await expect(flow.getByText('curate', { exact: true })).toBeVisible();
        await expect(flow.getByText('Dataset version', { exact: true })).toBeVisible();
        await expect(flow.getByText('freeze', { exact: true })).toBeVisible();
        await expect(flow.getByText('Experiment', { exact: true })).toBeVisible();
        await expect(flow.getByText('compare', { exact: true })).toBeVisible();
        await expect(flow.getByText('Offline evaluator', { exact: true })).toBeVisible();
        await expect(flow.getByText('calibrate', { exact: true })).toBeVisible();
        await expect(flow.getByText('Release gate', { exact: true })).toBeVisible();
        await expect(flow.getByText('decide', { exact: true })).toBeVisible();

        const nav = page.getByRole('navigation', { name: 'Feedback loop stages' });
        await expect(nav.getByText('Trace / CAPTURE', { exact: true })).toBeVisible();
        await expect(nav.getByText('Runtime evaluator / ROUTE', { exact: true })).toBeVisible();
        await expect(nav.getByText('Candidate / CURATE + Version / FREEZE', { exact: true })).toBeVisible();
        await expect(nav.getByText('Offline evaluator / CALIBRATE', { exact: true })).toBeVisible();
        await expect(nav.getByText('Release gate / DECIDE', { exact: true })).toBeVisible();
    });

    test('glossary letter and pill navigation defaults to rubric', async ({ page }) => {
        await page.goto('/?embed=feedback-loop');
        await page.getByRole('button', { name: 'Glossary' }).click();

        const letterNav = page.locator('.feedback-loop-glossary__letters');
        const termPills = page.locator('.feedback-loop-glossary__terms');

        await expect(page.getByRole('heading', { name: 'Feedback-loop terms' })).toBeVisible();
        await expect(letterNav.getByRole('button', { name: 'R', exact: true })).toHaveClass(/feedback-loop-glossary__letter--active/);
        await expect(termPills.getByRole('button', { name: 'Rubric', exact: true })).toHaveClass(/feedback-loop-glossary__pill--active/);

        const definition = page.locator('.feedback-loop-glossary__definition');
        await expect(definition.getByRole('heading', { name: 'Rubric' })).toBeVisible();
        await expect(definition).toContainText('document, prompt, checklist, scoring guide, config, or evaluator instruction');
        await expect(definition).toContainText('faithfulness, compliance_verdict, compliance_category, and compliance_severity');
        await expect(definition.getByRole('link', { name: /Standalone rubric doc/ })).toHaveAttribute('href', '../docs/evaluation/northwind-support-judge-rubric.md');
        await expect(definition.getByRole('link', { name: /Runnable JUDGE_SYSTEM/ })).toHaveAttribute('href', '../16-user-feedback-loop/backend/prompts.py#L158-L201');
        await expect(definition.getByRole('link', { name: /Rubric blind spots/ })).toHaveAttribute('href', '../16-user-feedback-loop/README.md#rubric-blind-spots-and-few-shot-fixes');

        await letterNav.getByRole('button', { name: 'S', exact: true }).click();
        await expect(termPills.getByRole('button', { name: 'Score', exact: true })).toHaveClass(/feedback-loop-glossary__pill--active/);
        await expect(definition.getByRole('heading', { name: 'Score' })).toBeVisible();
        await expect(definition).not.toContainText('JUDGE_SYSTEM');

        await termPills.getByRole('button', { name: 'Score config', exact: true }).click();
        await expect(definition.getByRole('heading', { name: 'Score config' })).toBeVisible();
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
