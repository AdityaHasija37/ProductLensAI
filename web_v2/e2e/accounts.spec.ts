// End-to-end test of accounts: email-link sign-in, saving to the account, share links and sign-out.
// Runs against the test-only app on :8783 with a fake sign-in service on :8791 (e2e/serve_test_app.py).
import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";

const APP = "http://127.0.0.1:8783";
const AUTH = "http://127.0.0.1:8791";

async function openNav(page: Page) {
  const menu = page.locator(".menu-btn");
  if (await menu.isVisible()) await menu.click();
}

test("sign in by email link, save, share, revoke and sign out", async ({ page, browser, request }, info) => {
  const email = `e2e-${info.project.name}-${Date.now()}@example.com`;

  // a draft saved before signing in
  await page.goto(`${APP}/new`);
  await page.evaluate(() => localStorage.clear());
  await page.reload();
  await page.locator("#product").fill("Before sign-in");
  await page.locator("#feature").fill("A feature drafted while signed out");
  await page.locator("#objective").fill("Check it moves to the account");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByText("Draft saved in this browser.")).toBeVisible();

  // sign in
  await openNav(page);
  await page.locator("#nav").getByRole("link", { name: "Sign in" }).click();
  await page.getByLabel("Email").fill(email);
  await page.getByRole("button", { name: "Email me a sign-in link" }).click();
  await expect(page.getByRole("heading", { name: "Check your email" })).toBeVisible();
  const { link } = await (await request.get(`${AUTH}/test/last-link?email=${encodeURIComponent(email)}`)).json();
  expect(link).toMatch(/\/auth\/v1\/verify\?token=.*redirect_to=http%3A%2F%2F127\.0\.0\.1%3A8783%2Fauth%2Fconfirm/);
  await page.goto(link); // like clicking the email: Supabase verifies, then redirects back with ?code=
  await expect(page).toHaveURL(`${APP}/research`); // the one-time code is gone from the address
  await expect(page.getByText(`Saved to your account (${email})`)).toBeVisible();

  // move the browser draft into the account
  await page.getByRole("button", { name: "Move all to my account" }).click();
  await expect(page.getByText(/Moved 1 item/)).toBeVisible();
  await expect(page.getByRole("heading", { name: "In this browser" })).toBeHidden();
  await expect(page.getByRole("link", { name: "Before sign-in" })).toBeVisible();

  // finalize the example while signed in: it is saved to the account
  await page.goto(`${APP}/examples/saved-cart-reminders`);
  await page.getByRole("button", { name: "Review and finalize" }).click();
  const dialog = page.getByRole("dialog", { name: "Review and finalize" });
  const boxes = dialog.getByRole("checkbox");
  for (let i = 0; i < (await boxes.count()); i++) await boxes.nth(i).check();
  await dialog.getByLabel("Your name").fill("Account Reviewer");
  await dialog.getByRole("button", { name: "Finalize brief" }).click();
  await expect(page.getByText("Brief finalized and saved to your account.")).toBeVisible();
  await page.getByRole("button", { name: "Open in your account to share" }).click();
  await expect(page).toHaveURL(/\/research\/[0-9a-f-]{36}$/);

  // create a share link
  await page.getByRole("button", { name: "Create link" }).click();
  const linkBox = page.getByLabel("Share link");
  await expect(linkBox).toHaveValue(/\/s\/[A-Za-z0-9_-]{32}$/);
  const shareUrl = await linkBox.inputValue();

  // a stranger opens it without signing in
  const stranger = await browser.newContext();
  const other = await stranger.newPage();
  await other.goto(shareUrl);
  await expect(other.getByText("Shared read-only copy.")).toBeVisible();
  await expect(other.getByText("Account Reviewer").first()).toBeVisible();
  expect(await other.content()).not.toContain(email);

  // revoke: the stranger's link stops working
  await page.getByRole("button", { name: "Revoke" }).click();
  await expect(page.getByText("Link revoked. It no longer works.")).toBeVisible();
  await other.reload();
  await expect(other.getByRole("heading", { name: "This link isn't available" })).toBeVisible();
  await stranger.close();

  // sign out
  await openNav(page);
  const account = page.locator(".account > button");
  if (await account.isVisible()) await account.click();
  await page.getByRole("button", { name: "Sign out" }).click();
  await openNav(page);
  await expect(page.locator("#nav").getByRole("link", { name: "Sign in" })).toBeVisible();
  expect(await page.evaluate(() => localStorage.getItem("productlens.v2.session"))).toBeNull();
});

async function emailLink(page: Page, request: import("@playwright/test").APIRequestContext, email: string) {
  await page.goto(`${APP}/signin`);
  await page.getByLabel("Email").fill(email);
  await page.getByRole("button", { name: "Email me a sign-in link" }).click();
  await expect(page.getByRole("heading", { name: "Check your email" })).toBeVisible();
  return (await (await request.get(`${AUTH}/test/last-link?email=${encodeURIComponent(email)}`)).json()).link as string;
}

test("a link opened in a different browser does not sign it in", async ({ page, browser, request }, info) => {
  const link = await emailLink(page, request, `other-browser-${info.project.name}-${Date.now()}@example.com`);
  const ctx = await browser.newContext();
  const other = await ctx.newPage();
  await other.goto(link);
  await expect(other.getByRole("heading", { name: "That link didn't work" })).toBeVisible();
  await expect(other.getByText("same browser")).toBeVisible();
  expect(await other.evaluate(() => localStorage.getItem("productlens.v2.session"))).toBeNull();
  await ctx.close();
});

test("an older-style link with tokens in the address fragment also works", async ({ page, request }) => {
  const { link } = await (await request.get(`${AUTH}/test/implicit-link?email=implicit@example.com`)).json();
  await page.goto(`${APP}${link}`);
  await expect(page).toHaveURL(`${APP}/research`);
  await expect(page.getByText("Saved to your account (implicit@example.com)")).toBeVisible();
});

test("delete the account and everything in it", async ({ page, browser, request }, info) => {
  const email = `delete-${info.project.name}-${Date.now()}@example.com`;
  await page.goto(await emailLink(page, request, email));
  await expect(page).toHaveURL(`${APP}/research`);
  // save and share a brief
  await page.goto(`${APP}/examples/saved-cart-reminders`);
  await page.getByRole("button", { name: "Review and finalize" }).click();
  const dialog = page.getByRole("dialog", { name: "Review and finalize" });
  const boxes = dialog.getByRole("checkbox");
  for (let i = 0; i < (await boxes.count()); i++) await boxes.nth(i).check();
  await dialog.getByLabel("Your name").fill("To Be Deleted");
  await dialog.getByRole("button", { name: "Finalize brief" }).click();
  await page.getByRole("button", { name: "Open in your account to share" }).click();
  await page.getByRole("button", { name: "Create link" }).click();
  const shareUrl = await page.getByLabel("Share link").inputValue();

  await page.goto(`${APP}/research`);
  await page.getByRole("button", { name: "Delete account…" }).click();
  const confirm = page.getByRole("dialog", { name: "Delete your account?" });
  const del = confirm.getByRole("button", { name: "Delete account" });
  await expect(del).toBeDisabled();
  await confirm.getByLabel("Type delete to confirm").fill("delete");
  await del.click();
  await expect(page).toHaveURL(`${APP}/`);
  await expect(page.getByText("Your account and everything saved in it were deleted.")).toBeVisible();
  expect(await page.evaluate(() => localStorage.getItem("productlens.v2.session"))).toBeNull();

  const ctx = await browser.newContext();
  const other = await ctx.newPage();
  await other.goto(shareUrl);
  await expect(other.getByRole("heading", { name: "This link isn't available" })).toBeVisible();
  await ctx.close();
});

test("a used sign-in link is refused", async ({ page }) => {
  // what Supabase sends back for a used or expired link
  await page.goto(`${APP}/auth/confirm#error=access_denied&error_code=otp_expired&error_description=Email+link+is+invalid+or+has+expired`);
  await expect(page.getByRole("heading", { name: "That link didn't work" })).toBeVisible();
  await expect(page.getByText("Email link is invalid or has expired.")).toBeVisible();
  await expect(page).toHaveURL(`${APP}/auth/confirm`);
});
