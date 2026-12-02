import { expect, test } from '@playwright/test';

test.describe('Langfuse 101 presentation deck', () => {
    test('renders one viewport slide with persistent presenter mark', async ({ page }) => {
        await page.goto('/');

        await expect(page.getByRole('heading', { name: 'From first trace to production confidence' })).toBeVisible();
        await expect(page.getByLabel('Presenter')).toContainText('Byron Thanopoulos');
        await expect(page.getByLabel('Presenter')).toContainText('AI Engineer');

        const viewportHeight = page.viewportSize().height;
        const shellBox = await page.locator('.proto-shell').boundingBox();
        expect(Math.round(shellBox.height)).toBe(viewportHeight);

        const presenterBox = await page.getByLabel('Presenter').boundingBox();
        const viewportWidth = page.viewportSize().width;
        expect(presenterBox.x + presenterBox.width).toBeLessThanOrEqual(viewportWidth);
        expect(presenterBox.y + presenterBox.height).toBeLessThanOrEqual(viewportHeight);
        expect(presenterBox.x).toBeGreaterThan(viewportWidth * 0.75);
    });

    test('moves from simple concepts to production practices', async ({ page }) => {
        await page.goto('/');

        await page.getByRole('button', { name: /Why observability first/i }).click();
        await expect(page.getByRole('heading', { name: 'A trace is the smallest production truth' })).toBeVisible();

        await page.getByRole('button', { name: /Users and sessions/i }).click();
        await expect(page.getByRole('heading', { name: 'Production quality is measured across real journeys' })).toBeVisible();

        await page.keyboard.press('ArrowRight');
        await expect(page.getByText(/\d+\s*\/\s*\d+\s*·\s*2\s*\/\s*3/)).toBeVisible();
    });
});
