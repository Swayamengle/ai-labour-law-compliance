import { test, expect } from '@playwright/test';

test('Smoke Test: Application loads and navigation works', async ({ page }) => {
  // 1. Open the homepage
  await page.goto('/');

  // 2. Confirm the page loads (e.g. title or text exists)
  await expect(page.locator('text=Legal AI').first()).toBeVisible();

  // 3. Navigate to login/signup
  const loginLink = page.locator('text=Sign In').first();
  await loginLink.click();

  // 4. Confirm the browser can interact with the application
  await expect(page).toHaveURL(/.*login/);
  await expect(page.locator('text=Welcome back').first()).toBeVisible();
});
