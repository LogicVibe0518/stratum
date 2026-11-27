import { expect, test } from "@playwright/test";

/**
 * The API on its own: health, the public config, sign-in refusals, and one demo session
 * used to read the clients and posts the editor reads. No AI is called.
 */

test("the server reports itself healthy, with every AI task served", async ({ request }) => {
  const response = await request.get("/healthz");
  expect(response.status()).toBe(200);
  const body = await response.json();
  expect(body.status).toBe("ok");
  expect(body.supabase).toBe(true);
  expect(body.unserved_tasks).toEqual([]);
  expect(body.templates.length).toBeGreaterThan(0);
});

test("the public config names Supabase and the demo, and nothing secret", async ({ request }) => {
  const response = await request.get("/api/config");
  expect(response.status()).toBe(200);
  const config = await response.json();
  expect(Object.keys(config).sort()).toEqual(["demo", "key", "url"]);
  expect(config.url).toMatch(/^https:\/\//);
  expect(config.demo).toBe(true);
  // The publishable key is meant to be public; a secret key must never be here.
  expect(config.key).not.toMatch(/^sb_secret_/);
});

test("the API refuses a request without a sign-in", async ({ request }) => {
  for (const path of ["/api/posts", "/api/clients"]) {
    const response = await request.get(path);
    expect([401, 403]).toContain(response.status());
  }
});

test.describe("with one demo session", () => {
  let headers: Record<string, string> = {};
  let visitor = "";

  test.beforeAll(async ({ request }) => {
    const session = await request.post("/api/demo");
    test.skip(session.status() === 429, "Demo sign-ins are rate-limited right now; try later.");
    expect(session.status()).toBe(200);
    const body = await session.json();
    visitor = body.visitor;
    expect(typeof body.access_token).toBe("string");
    expect(visitor).toMatch(/^[0-9a-f]{12}$/);
    headers = { Authorization: `Bearer ${body.access_token}`, "X-Demo-Visitor": visitor };
  });

  test("it reads the demo's clients and its own copies of the posts", async ({ request }) => {
    const clients = await request.get("/api/clients", { headers });
    expect(clients.status()).toBe(200);
    const names = (await clients.json()).map((client: { name: string }) => client.name);
    expect(names).toEqual(["Kowalski Plumbing & Heating", "Lone Star Roofing", "Sparkle Squad Cleaning"]);

    const posts = await request.get("/api/posts", { headers });
    expect(posts.status()).toBe(200);
    const slugs = (await posts.json()).map((post: { slug: string }) => post.slug);
    expect(slugs).toHaveLength(4);
    for (const slug of slugs) expect(slug.endsWith(`--${visitor}`)).toBe(true);
  });

  test("it cannot add a client: the demo edits, it does not create", async ({ request }) => {
    const response = await request.post("/api/clients", {
      headers,
      data: { name: "Should not exist" },
    });
    expect(response.status()).toBe(403);
  });
});
