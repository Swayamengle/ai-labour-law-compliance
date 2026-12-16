# LexJuris Frontend

React + TypeScript + Vite + Tailwind CSS frontend for the AI Labour Law Compliance platform.

## Running Locally

From `frontend/`:

```powershell
npm install
npm run dev
```

## Build & Type Check

```powershell
npm run build
npm run lint
```

## End-to-End Tests

Playwright specs live in `frontend/tests/e2e/` and write reports/artifacts to `../test-results/`.

```powershell
npx playwright test --list
npx playwright test
```
