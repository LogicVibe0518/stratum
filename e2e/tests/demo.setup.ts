import { test as setup } from "@playwright/test";
import { PostsPage } from "./pages/posts";

/**
 * One demo sign-in per browser, through the real "Try the demo" button, saved for every
 * test that browser runs. Each saved session is its own demo visitor.
 */
for (const browser of ["chromium", "firefox", "webkit"]) {
  setup(`sign in to the demo for ${browser}`, async ({ browser: chrome }) => {
    const context = await chrome.newContext();
    const page = await context.newPage();
    const posts = new PostsPage(page);
    await posts.openDemo();
    await posts.expectLoaded();
    await context.storageState({ path: `.auth/demo-${browser}.json` });
    await context.close();
  });
}
