import { expect, type Locator, type Page } from "@playwright/test";

/** The front page and the list of posts. */
export class PostsPage {
  readonly heading: Locator;
  readonly cards: Locator;
  readonly clients: Locator;
  readonly demoBanner: Locator;

  constructor(readonly page: Page) {
    this.heading = page.getByRole("heading", { name: "Posts" });
    this.cards = page.locator("button.post-card");
    this.clients = page.getByRole("group", { name: "Clients" });
    this.demoBanner = page.getByRole("note");
  }

  /** The front page, signed out, then "Try the demo". */
  async openDemo(): Promise<void> {
    await this.page.goto("/app");
    await this.page.getByRole("button", { name: "Try the demo" }).click();
  }

  async goto(): Promise<void> {
    await this.page.goto("/app");
  }

  async expectLoaded(): Promise<void> {
    await expect(this.heading).toBeVisible();
    await expect(this.cards.first()).toBeVisible({ timeout: 45_000 });
  }

  card(name: string | RegExp): Locator {
    return this.cards.filter({ hasText: name });
  }

  async showClient(name: string): Promise<void> {
    const chip = this.clients.getByRole("button", { name });
    await chip.click();
    await expect(chip).toHaveAttribute("aria-pressed", "true");
  }
}
