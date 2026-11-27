import { expect, test } from "@playwright/test";

// Signed out: this file ignores the saved demo session.
test.use({ storageState: { cookies: [], origins: [] } });

test("the front page offers the demo and sign-in, with no errors", async ({ page }) => {
  const errors: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  page.on("pageerror", (error) => errors.push(error.message));

  const response = await page.goto("/");
  expect(response?.ok()).toBe(true);
  await expect(page).toHaveURL(/\/app\/?$/);
  await expect(page).toHaveTitle("Stratum");
  await expect(page.getByRole("button", { name: "Try the demo" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  expect(errors).toEqual([]);
});

test("an unknown page inside the app says so instead of breaking", async ({ page }) => {
  await page.goto("/app/no-such-page");
  await expect(page.getByRole("button", { name: /Try the demo|Go to posts/ })).toBeVisible();
});
