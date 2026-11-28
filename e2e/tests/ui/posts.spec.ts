import { expect, test } from "@playwright/test";
import { PostsPage } from "../pages/posts";

test.beforeEach(async ({ page }) => {
  await new PostsPage(page).goto();
});

test("the demo shows its banner and four posts from three clients", async ({ page }) => {
  const posts = new PostsPage(page);
  await posts.expectLoaded();
  await expect(posts.demoBanner).toContainText("Shared demo");
  await expect(posts.cards).toHaveCount(4);
  await expect(posts.clients.getByRole("button")).toHaveText([
    "All clients",
    "Kowalski Plumbing & Heating",
    "Lone Star Roofing",
    "Sparkle Squad Cleaning",
  ]);
  // A visitor sees post names, never the "--<visitor>" suffix of their own copies.
  for (const title of await posts.cards.locator(".title").allInnerTexts()) {
    expect(title).not.toContain("--");
  }
});

test("choosing a client shows only that client's posts", async ({ page }) => {
  const posts = new PostsPage(page);
  await posts.expectLoaded();
  await posts.showClient("Lone Star Roofing");
  await expect(posts.cards).toHaveCount(1);
  await expect(posts.cards).toContainText(["Free storm inspection"]);
  await posts.showClient("All clients");
  await expect(posts.cards).toHaveCount(4);
});

test("every post card gets its picture", async ({ page }) => {
  const posts = new PostsPage(page);
  await posts.expectLoaded();
  await expect(posts.cards.locator(".post-thumb img")).toHaveCount(4, { timeout: 45_000 });
});
