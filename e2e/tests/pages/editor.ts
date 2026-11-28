import { expect, type Locator, type Page, type Response } from "@playwright/test";

export type Size = "Post" | "Square" | "Story" | "Banner";
export type Panel = "Designs" | "Photos" | "Layers" | "Brand" | "History";

const ASPECT: Record<Size, string> = { Post: "4x5", Square: "1x1", Story: "9x16", Banner: "16x9" };

/** The editor for one post: the poster, its sizes, the side panels and the toolbar. */
export class EditorPage {
  readonly canvas: Locator;
  readonly sizes: Locator;
  readonly undo: Locator;
  readonly redo: Locator;
  readonly status: Locator;
  readonly layers: Locator;
  readonly photos: Locator;

  constructor(readonly page: Page) {
    this.canvas = page.getByRole("application", { name: "Poster canvas" });
    this.sizes = page.getByRole("tablist", { name: "Sizes" });
    this.undo = page.getByRole("button", { name: "Undo", exact: true });
    this.redo = page.getByRole("button", { name: "Redo", exact: true });
    this.status = page.locator("span.saved[role=status]");
    this.layers = page.getByRole("listbox", { name: "Layers" });
    this.photos = page.getByLabel("Photos", { exact: true });
  }

  async expectLoaded(): Promise<void> {
    await expect(this.canvas).toBeVisible({ timeout: 45_000 });
    await expect(this.size("Post")).toHaveAttribute("aria-selected", "true");
  }

  size(name: Size): Locator {
    return this.sizes.getByRole("tab", { name: new RegExp(`^${name}`) });
  }

  /** Switches size and waits for that size's poster to arrive from the server. */
  async showSize(name: Size): Promise<Response> {
    const loaded = this.page.waitForResponse(
      (r) => r.url().includes(`/canvas?aspect=${ASPECT[name]}`) && r.ok(),
    );
    await this.size(name).click();
    return loaded;
  }

  panelTab(name: Panel): Locator {
    return this.page.locator(".rail-tabs [role=tab]").filter({ hasText: name });
  }

  async openPanel(name: Panel): Promise<void> {
    await this.panelTab(name).click();
    await expect(this.panelTab(name)).toHaveAttribute("aria-selected", "true");
  }

  layer(kind: string | RegExp): Locator {
    return this.layers.getByRole("option").filter({ hasText: kind });
  }

  /** A change from the panels: no AI, saved as a new version of the poster. */
  async applyAndWait(action: () => Promise<void>): Promise<Response> {
    const saved = this.page.waitForResponse(
      (r) => /\/api\/posts\/[^/]+\/edit$/.test(new URL(r.url()).pathname) && r.request().method() === "POST",
    );
    await action();
    return saved;
  }
}
