# Frontend Tests

All frontend automated tests live under `frontend/tests/`.

## Structure

- `e2e/` — Playwright end-to-end specs (`smoke.spec.ts`, `full_e2e.spec.ts`)

Generated reports and failure artifacts are written to root `test-results/`:
- `../test-results/frontend/` — traces, screenshots, videos
- `../test-results/playwright/` — HTML report

## Running Playwright Tests

From the `frontend/` directory:

```powershell
# List discovered tests
npx playwright test --list

# Run all E2E tests
npx playwright test

# Run specific E2E spec
npx playwright test tests/e2e/smoke.spec.ts
npx playwright test tests/e2e/full_e2e.spec.ts
```

Make sure the frontend dev server (`npm run dev`, default `http://localhost:5173`) and backend API are running before executing live E2E specs.
