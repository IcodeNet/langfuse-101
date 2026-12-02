import { expect, test } from "@playwright/test";

test("workshop dataset tab renders all three JSONL datasets with row and line numbers", async ({ page }) => {
  await page.goto("/");

  await page.getByRole("button", { name: /Workshop · Scorer Setup/ }).click();
  await page.getByRole("tab", { name: "Datasets" }).click();

  await expect(page.getByRole("heading", { name: "How this lesson connects" })).toBeVisible();
  await expect(page.locator(".dataset-preview")).toContainText("20 JSONL rows");
  await expect(page.locator(".dataset-preview tbody tr")).toHaveCount(20);
  await expect(page.locator(".dataset-preview tbody tr").first().locator("td").first()).toHaveText("01");
  await expect(page.locator(".dataset-json-line__number").first()).toHaveText("1");

  await page.locator("#dataset-select").selectOption("northwind-compliance-judge-calibration");
  await expect(page.locator(".dataset-preview__summary")).toContainText("Reviewer-labelled compliance examples");
  await expect(page.getByRole("link", { name: "Open JSONL source" })).toHaveAttribute(
    "href",
    /northwind-compliance-judge-calibration\.jsonl$/,
  );

  await page.locator("#dataset-select").selectOption("northwind-tone-judge-calibration");
  await expect(page.locator(".dataset-preview__summary")).toContainText("Reviewer-labelled tone examples");
});

test("collapsed guide columns keep accessible labels and selected lesson context", async ({ page }) => {
  await page.goto("/");

  await page.getByRole("button", { name: /Workshop · Scorer Setup/ }).click();
  await page.getByRole("button", { name: "Collapse course ladder" }).click();
  await expect(page.getByRole("button", { name: "Expand course ladder" })).toBeVisible();
  await expect(page.locator(".lesson-rail__collapsed-title")).toContainText("Workshop · Scorer Setup");

  await page.getByRole("button", { name: "Collapse lesson details" }).click();
  await expect(page.getByRole("button", { name: "Expand lesson details" })).toBeVisible();
  await expect(page.locator(".lesson-panel__collapsed-content")).toContainText("Lesson details");
  await expect(page.locator(".lesson-panel__collapsed-content")).toContainText("Workshop · Scorer Setup");
});

test("README links use the guide link styling", async ({ page }) => {
  await page.goto("/");

  await page.getByRole("button", { name: /Workshop · Scorer Setup/ }).click();
  await page.getByRole("tab", { name: "README" }).click();

  const markdownLink = page.locator(".readme-preview__body a").first();
  await expect(markdownLink).toBeVisible();

  const styles = await markdownLink.evaluate((element) => {
    const computed = window.getComputedStyle(element);
    return {
      color: computed.color,
      fontWeight: computed.fontWeight,
      textDecorationThickness: computed.textDecorationThickness,
    };
  });

  expect(styles.color).toBe("rgb(51, 65, 85)");
  expect(Number(styles.fontWeight)).toBeGreaterThanOrEqual(700);
  expect(styles.textDecorationThickness).not.toBe("auto");
});