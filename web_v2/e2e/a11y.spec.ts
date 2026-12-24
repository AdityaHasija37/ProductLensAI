// Automated accessibility scan (axe-core) of every page, on desktop and mobile, against WCAG 2.2 A and AA.
// Any violation fails the test; the full axe output is attached to the report.
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import type { Page, TestInfo } from "@playwright/test";

const TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

async function scan(page: Page, info: TestInfo, name: string) {
  const result = await new AxeBuilder({ page }).withTags(TAGS).analyze();
  await info.attach(`axe-${name}.json`, { body: JSON.stringify(result.violations, null, 2), contentType: "application/json" });
  const summary = result.violations.map((v) => `${v.impact} ${v.id}: ${v.help} (${v.nodes.length}) e.g. ${v.nodes[0]?.target.join(" ")}`);
  expect(summary, `${name}`).toEqual([]);
}

const PAGES: [string, string][] = [
  ["home", "/"],
  ["new-research", "/new"],
  ["my-research", "/research"],
  ["about", "/about"],
  ["example", "/examples/saved-cart-reminders"],
  ["sign-in-off", "/signin"],
  ["revoked-link", "/s/" + "a".repeat(32)],
  ["not-found", "/no-such-page"],
];

for (const [name, path] of PAGES) {
  test(`axe: ${name}`, async ({ page }, info) => {
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await scan(page, info, name);
  });
}

test("axe: example with evidence open and the finalize dialog", async ({ page }, info) => {
  await page.goto("/examples/saved-cart-reminders");
  await page.locator("details summary").first().click();
  await scan(page, info, "example-evidence-open");
  await page.getByRole("button", { name: "Review and finalize" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await scan(page, info, "finalize-dialog");
});

test("axe: new research with validation errors", async ({ page }, info) => {
  await page.goto("/new");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByText("Required.").first()).toBeVisible();
  await scan(page, info, "new-research-errors");
});

test("axe: sign-in page with accounts on", async ({ page }, info) => {
  await page.goto("http://127.0.0.1:8783/signin");
  await expect(page.getByLabel("Email")).toBeVisible();
  await scan(page, info, "sign-in-on");
});

test("axe: signed-in My Research and the delete-account dialog", async ({ page, request }, info) => {
  const email = `a11y-${info.project.name}@example.com`;
  const { link } = await (await request.get(`http://127.0.0.1:8791/test/implicit-link?email=${email}`)).json();
  await page.goto(`http://127.0.0.1:8783${link}`);
  await expect(page.getByRole("heading", { name: "Your account" })).toBeVisible();
  await scan(page, info, "my-research-signed-in");
  await page.getByRole("button", { name: "Delete account…" }).click();
  await expect(page.getByRole("dialog", { name: "Delete your account?" })).toBeVisible();
  await scan(page, info, "delete-account-dialog");
});
