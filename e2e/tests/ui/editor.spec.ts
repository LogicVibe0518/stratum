import { expect, test } from "@playwright/test";
import { EditorPage } from "../pages/editor";
import { PostsPage } from "../pages/posts";

// One post, opened fresh for each test. Each browser is its own demo visitor, so these
// edits land on that browser's own copy and never on another visitor's poster.
const POST = "Free storm inspection";

test.beforeEach(async ({ page }) => {
  const posts = new PostsPage(page);
  await posts.goto();
  await posts.expectLoaded();
  await posts.card(POST).click();
  await new EditorPage(page).expectLoaded();
});

test("a post opens on its poster, with four sizes and five panels", async ({ page }) => {
  const editor = new EditorPage(page);
  await expect(editor.sizes.getByRole("tab")).toHaveText([/^Post/, /^Square/, /^Story/, /^Banner/]);
  for (const panel of ["Designs", "Photos", "Layers", "Brand", "History"] as const) {
    await expect(editor.panelTab(panel)).toBeVisible();
  }
  await expect(editor.undo).toBeDisabled();
  await expect(editor.redo).toBeDisabled();
});

test("each size has its own poster", async ({ page }) => {
  const editor = new EditorPage(page);
  for (const size of ["Square", "Story", "Banner", "Post"] as const) {
    const response = await editor.showSize(size);
    expect(response.status()).toBe(200);
    await expect(editor.size(size)).toHaveAttribute("aria-selected", "true");
    await expect(editor.canvas).toBeVisible();
  }
});

test("the photos panel shows the client's photos, one of them on the poster", async ({ page }) => {
  const editor = new EditorPage(page);
  await editor.openPanel("Photos");
  const photos = editor.photos.getByRole("button", { name: /^(Photo|People|Place|Object|Vehicle|Graphic)/ });
  await expect(photos.first()).toBeVisible();
  expect(await photos.count()).toBeGreaterThanOrEqual(2);
  await expect(editor.photos.getByRole("button", { name: /on the poster$/ })).toHaveCount(1);
});

test("the layers panel lists the poster's words, shapes, photo and logo", async ({ page }) => {
  const editor = new EditorPage(page);
  await editor.openPanel("Layers");
  for (const kind of ["Headline", "Offer line", "Call to action", "Logo", "Photo"]) {
    await expect(editor.layer(kind)).toHaveCount(1);
  }
});

test("a change in the panels is saved, and undo and redo bring it back and forth", async ({ page }) => {
  const editor = new EditorPage(page);
  await editor.openPanel("Layers");
  await editor.layer("Headline").click();
  await expect(editor.layer("Headline")).toHaveAttribute("aria-selected", "true");

  const bigger = page.getByRole("button", { name: "Bigger (this post)" });
  const saved = await editor.applyAndWait(() => bigger.click());
  expect(saved.status()).toBe(200);
  await expect(editor.status).toContainText("All changes saved");
  await expect(editor.undo).toBeEnabled();

  await editor.undo.click();
  await expect(editor.redo).toBeEnabled();
  await expect(editor.status).toContainText("All changes saved");

  await editor.redo.click();
  await expect(editor.undo).toBeEnabled();
  await expect(editor.status).toContainText("All changes saved");
  // Leave the copy as it was: one more undo.
  await editor.undo.click();
  await expect(editor.status).toContainText("All changes saved");
});

// Costs real AI money (about $0.0005), so it runs only when asked: STRATUM_E2E_AI=1.
test("asking Stratum in plain English changes the poster @ai", async ({ page }) => {
  test.skip(!process.env.STRATUM_E2E_AI, "AI test: set STRATUM_E2E_AI=1 to run it");
  const box = page.getByRole("textbox", { name: "Ask Stratum" });
  // The chat is open on a wide screen; on a narrow one it opens from its button.
  if (!(await box.isVisible())) await page.getByRole("button", { name: "Ask Stratum" }).click();
  await box.fill("Make the headline bigger");
  const answered = page.waitForResponse((r) => r.url().endsWith("/tweak"), { timeout: 45_000 });
  await page.getByRole("button", { name: "Send" }).click();
  expect((await answered).status()).toBe(200);
  await expect(page.getByRole("button", { name: "Undo", exact: true })).toBeEnabled();
  await expect(page.locator("span.saved[role=status]")).toContainText("All changes saved");
  // Leave the copy as it was.
  await page.getByRole("button", { name: "Undo", exact: true }).click();
});
