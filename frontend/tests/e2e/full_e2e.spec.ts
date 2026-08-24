import { test, expect } from '@playwright/test';

// Use a unique suffix to avoid database collisions during test reruns
const uniqueId = Date.now().toString();
const userA = {
  username: `usera_${uniqueId}`,
  email: `usera_${uniqueId}@test.com`,
  password: 'StrongPassword123!'
};
const userB = {
  username: `userb_${uniqueId}`,
  email: `userb_${uniqueId}@test.com`,
  password: 'StrongPassword123!'
};

test.describe('Legal AI E2E QA Audit', () => {

  test('Auth Flow: Signup, Login, and Account Isolation', async ({ page }) => {
    // 1. Signup User A
    await page.goto('/signup');
    await expect(page.locator('text=Create your account').first()).toBeVisible();
    await page.fill('input[name="fullName"]', 'User A Test');
    await page.fill('input[name="username"]', userA.username);
    await page.fill('input[name="email"]', userA.email);
    await page.fill('input[name="password"]', userA.password);
    await page.fill('input[name="confirmPassword"]', userA.password);
    await page.fill('input[name="dob"]', '1990-01-01');
    await page.click('button[type="submit"]');

    // 2. Verify redirect to /app (auto-login on signup)
    await expect(page).toHaveURL(/.*app/);
    
    // 3. Create a chat for User A
    await page.click('button:has-text("New Analysis")');
    // Wait for the new chat to appear in the sidebar or active chat window
    await expect(page.locator('div.flex.items-center.justify-between.group').locator('text="New Analysis"')).toHaveCount(1, { timeout: 15000 }); // chat message area

    // Send a message
    const chatInput = page.locator('textarea[placeholder="Ask about compliance or request a PDF report..."]');
    await chatInput.fill('Hello, this is User A testing the E2E flow.');
    await page.click('button:has(svg.lucide-send)');
    
    // Wait for the message to appear in the thread
    await expect(page.locator('text=Hello, this is User A testing the E2E flow.').first()).toBeVisible();

    // 4. Log out User A
    // Click Settings (gear icon in sidebar footer)
    await page.click('button[title="Settings"]');
    // Click Log Out in the modal
    await page.click('button:has(svg.lucide-log-out)');
    // Confirm Logout
    await page.click('button:has-text("Logout")');
    await expect(page).toHaveURL(/.*login/);

    // 5. Signup User B
    await page.goto('/signup');
    await page.fill('input[name="fullName"]', 'User B Test');
    await page.fill('input[name="username"]', userB.username);
    await page.fill('input[name="email"]', userB.email);
    await page.fill('input[name="password"]', userB.password);
    await page.fill('input[name="confirmPassword"]', userB.password);
    await page.fill('input[name="dob"]', '1990-01-01');
    await page.click('button[type="submit"]');

    // 6. Verify redirect to /app for User B
    await expect(page).toHaveURL(/.*app/);

    // 7. Verify Account Isolation: User B cannot see User A's messages
    // The sidebar should NOT contain User A's chat, and the message area should not have User A's message
    await expect(page.locator('text=Hello, this is User A testing the E2E flow.')).toHaveCount(0);
    
    // 8. Admin Route Protection
    // Try to navigate to admin dashboard
    await page.goto('/admin');
    // Should be redirected away since User B is not the developer account
    await expect(page).not.toHaveURL(/.*admin/);

    // Log out User B so they can access the login page
    await page.click('button[title="Settings"]');
    await page.click('button:has(svg.lucide-log-out)');
    await page.click('button:has-text("Logout")');
    await expect(page).toHaveURL(/.*login/);

    // 9. Forgot Password UI
    await page.goto('/login');
    await page.click('text=Forgot password?');
    await expect(page).toHaveURL(/.*forgot-password/);
    await expect(page.locator('text=Reset Password')).toBeVisible();
  });

});
