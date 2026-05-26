// SDD journey eval — A1: Sign-in page shows a single "Continue with Google" button.
// Default-FAIL: the assertion below is intentionally false. The first executor
// task is to make this pass.
import { test, expect } from "@playwright/test";

test('A1: New sign-in page shows a single "Continue with Google" button', async ({ page }) => {
  await page.goto("/login");
  await page.screenshot({ path: ".sdd/runs/001-google-oauth/latest/evidence/playwright/A1.png" });

  const btn = page.locator('[data-testid="signin-google"]');
  await expect(btn, "A1: Google sign-in button must be visible").toBeVisible();
  await expect(btn, "A1: button text").toHaveText(/continue with google/i);

  // Default-fail line — remove once T-001/T-002 are implemented
  expect(true, "default-fail until executor implements").toBe(false);
});
