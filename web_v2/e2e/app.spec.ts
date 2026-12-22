// End-to-end tests of the public 2.0 app (accounts off), on desktop and mobile.
import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";

const EXAMPLE = "/examples/saved-cart-reminders";

async function openNav(page: Page, label: string) {
  const menu = page.locator(".menu-btn");
  if (await menu.isVisible()) await menu.click();
  await page.locator("#nav").getByRole("link", { name: label, exact: true }).click();
}

async function noSidewaysScroll(page: Page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
}

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await page.evaluate(() => localStorage.clear());
});

test("home explains the product and leads to the example", async ({ page }) => {
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Validate product ideas");
  await expect(page.locator(".preview-bar").getByText("Live research is off")).toBeVisible();
  await noSidewaysScroll(page);
  await page.getByRole("link", { name: /example/i }).first().click();
  await expect(page).toHaveURL(new RegExp(EXAMPLE));
  await expect(page.getByText("Synthetic example.", { exact: false }).first()).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("[Example] Grocery delivery app");
  await noSidewaysScroll(page);
});

test("example brief shows labelled findings with evidence", async ({ page }) => {
  await page.goto(EXAMPLE);
  for (const label of ["Verified", "Interpretation", "Hypothesis"]) {
    await expect(page.getByText(label, { exact: true }).first()).toBeVisible();
  }
  const drawer = page.locator("details", { hasText: "Evidence" }).first();
  await drawer.locator("summary").click();
  await expect(drawer.locator("a[href^='https://']").first()).toBeVisible();
  await expect(page.getByRole("heading", { name: /Open issues/ })).toBeVisible();
});

test("review and finalize the example, then find it in My Research", async ({ page }) => {
  await page.goto(EXAMPLE);
  await page.getByRole("button", { name: "Review and finalize" }).click();
  const dialog = page.getByRole("dialog", { name: "Review and finalize" });
  await expect(dialog).toBeVisible();
  const finalize = dialog.getByRole("button", { name: "Finalize brief" });
  await expect(finalize).toBeDisabled();
  const boxes = dialog.getByRole("checkbox");
  const n = await boxes.count();
  expect(n).toBeGreaterThan(0);
  for (let i = 0; i < n; i++) await boxes.nth(i).check();
  await dialog.getByLabel("Your name").fill("E2E Reviewer");
  await finalize.click();
  await expect(dialog).toBeHidden();
  await expect(page.locator(".brief-head").getByText("Finalized", { exact: true })).toBeVisible();
  await expect(page.getByText("E2E Reviewer").first()).toBeVisible();

  await openNav(page, "My Research");
  await expect(page.getByRole("link", { name: "[Example] Grocery delivery app" })).toBeVisible();
  await expect(page.getByText("Finalized", { exact: true }).first()).toBeVisible();
});

test("exports download as Markdown and HTML", async ({ page }) => {
  await page.goto(EXAMPLE);
  for (const [button, ext] of [["Markdown", ".md"], ["HTML", ".html"]] as const) {
    const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: button, exact: true }).click()]);
    expect(download.suggestedFilename()).toMatch(new RegExp(`^productlens-saved-cart-reminders-draft\\${ext}$`));
    const path = await download.path();
    expect(path).toBeTruthy();
  }
});

test("new research: validation, save, edit and delete a browser draft", async ({ page }) => {
  await page.goto("/new");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByText("Required.").first()).toBeVisible();
  await expect(page.locator("#product")).toBeFocused();
  await expect(page.getByRole("button", { name: "Draft research plan" })).toBeDisabled();

  await page.locator("#product").fill("E2E test app");
  await page.locator("#feature").fill("A weekly digest email for inactive users");
  await page.locator("#objective").fill("Decide whether a digest brings users back");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByText("Draft saved in this browser.")).toBeVisible();

  await openNav(page, "My Research");
  const row = page.getByRole("row", { name: /E2E test app/ });
  await expect(row).toBeVisible();
  await row.getByRole("link", { name: "Edit" }).click();
  await expect(page.locator("#product")).toHaveValue("E2E test app");
  await page.locator("#product").fill("E2E test app (edited)");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Draft saved in this browser.")).toBeVisible();

  await openNav(page, "My Research");
  const edited = page.getByRole("row", { name: /E2E test app \(edited\)/ });
  await edited.getByRole("button", { name: "Delete" }).click();
  await page.getByRole("dialog", { name: "Delete this item?" }).getByRole("button", { name: "Delete" }).click();
  await expect(page.getByText("Nothing saved yet")).toBeVisible();
});

test("the academic version is still served at /academic/", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: /INFO 7375 version/ }).first().click();
  await expect(page).toHaveURL(/\/academic\//);
  await expect(page.locator("body")).toContainText("ProductLens");
});

test("unknown pages and revoked share links explain themselves", async ({ page }) => {
  await page.goto("/no-such-page");
  await expect(page.getByRole("heading", { name: "Page not found" })).toBeVisible();
  await page.goto("/s/" + "a".repeat(32));
  await expect(page.getByRole("heading", { name: "This link isn't available" })).toBeVisible();
});

test("a lost connection shows a plain message and recovers", async ({ page }) => {
  await page.route("**/v2/api/examples/**", (route) => route.abort());
  await page.goto(EXAMPLE);
  await expect(page.getByRole("alert")).toContainText("Couldn't reach ProductLens");
  await page.unroute("**/v2/api/examples/**");
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("[Example] Grocery delivery app");
});

test("navigation works at this screen size", async ({ page }) => {
  for (const label of ["New Research", "My Research", "About", "Home"]) {
    await openNav(page, label);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await noSidewaysScroll(page);
  }
});
