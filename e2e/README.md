# End-to-end tests (Playwright)

The real app in real browsers (Chromium, Firefox, WebKit), plus the API on its own,
against a running Stratum: the live demo by default.

```bash
cd e2e
npm ci
npx playwright install          # the three browsers, once
npm test                        # everything; `npm run test:chromium` for one browser + API
npx playwright test --ui        # watch them run, step by step
npm run report                  # the HTML report of the last run (on CI: the artifact)
```

- **Another server:** `STRATUM_URL=http://localhost:8000 npm test` (run `make web` then `make api`).
- **The AI test** (`@ai`, a plain-English edit, about $0.0005) is skipped unless
  `STRATUM_E2E_AI=1`.
- **Sign-ins:** the demo allows 10 per address per 10 minutes. A run signs in once per
  browser (`tests/demo.setup.ts`, saved in `.auth/`, git-ignored) and once for the API
  tests. To rerun UI tests without signing in again: `npx playwright test --no-deps`.
- **Each browser is its own demo visitor**, with its own copies of the posts, so edits in
  one browser never collide with another. Every edit is undone before the test ends.

| File | What it checks |
|---|---|
| `tests/ui/front-page.spec.ts` | the front page, signed out; no console errors; unknown pages |
| `tests/ui/posts.spec.ts` | the demo's posts, the client filter, every card's picture |
| `tests/ui/editor.spec.ts` | sizes, panels, photos, layers; a panel edit saved, undone, redone; `@ai` chat edit |
| `tests/api/api.spec.ts` | health, public config, refusals without sign-in, a demo session, demo limits |
| `tests/pages/*.ts` | page objects: one place for each screen's locators |

CI: `.github/workflows/e2e.yml`, nightly and on demand, with the HTML report (traces,
screenshots and videos of failures) as an artifact.
