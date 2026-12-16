import { expect, test } from "@playwright/test";

const ADMIN_EMAIL = process.env.E2E_ADMIN_EMAIL || "";
const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD || "";
const SCREENSHOT_DIR = process.env.E2E_SCREENSHOT_DIR || "";

test.describe("PayAssured Full-Stack E2E Verification", () => {
  test("login, verify live dashboard, assets, subscriptions, reports, notifications, settings, and capture screenshots", async ({
    page,
  }) => {
    test.skip(!ADMIN_EMAIL || !ADMIN_PASSWORD, "E2E_ADMIN_EMAIL and E2E_ADMIN_PASSWORD required");

    // 1. Protected route redirects unauthenticated users to /login
    await page.goto("/");
    await expect(page).toHaveURL(/\/login/);

    // 2. Sign in with real Argon2 + JWT + HttpOnly refresh cookie backend
    await page.getByLabel(/work email/i).fill(ADMIN_EMAIL);
    await page.getByLabel(/password/i).fill(ADMIN_PASSWORD);
    await page.getByRole("button", { name: /sign in/i }).click();

    // 3. Dashboard loads live metrics and 4 Recharts visualizations
    await expect(page.getByRole("heading", { name: /executive it dashboard/i })).toBeVisible();
    await expect(page.getByText("Total IT Assets")).toBeVisible();
    await expect(page.getByText("IT Assets by Category")).toBeVisible();
    await expect(page.getByText("Subscription Expenses by Category")).toBeVisible();
    await page.waitForTimeout(800);

    if (SCREENSHOT_DIR) {
      await page.screenshot({ path: `${SCREENSHOT_DIR}/dashboard.png`, fullPage: true });
    }

    // 4. IT Assets list + search + filter + Asset Detail + QR preview
    await page.getByRole("link", { name: /it assets/i }).click();
    await expect(page.getByRole("heading", { name: /it asset inventory/i })).toBeVisible();
    await expect(page.getByText("AST-2026-001")).toBeVisible();

    if (SCREENSHOT_DIR) {
      await page.screenshot({ path: `${SCREENSHOT_DIR}/it-asset-list.png`, fullPage: true });
    }

    await page.getByRole("link", { name: "AST-2026-001" }).click();
    await expect(page.getByText("Hardware Specification & Custody")).toBeVisible();
    await page.getByRole("button", { name: /generate preview/i }).click();
    await expect(page.getByAltText(/qr code for ast-2026-001/i)).toBeVisible();

    if (SCREENSHOT_DIR) {
      await page.screenshot({ path: `${SCREENSHOT_DIR}/it-asset-detail.png`, fullPage: true });
    }

    // 5. Subscriptions list + Subscription Detail
    await page.getByRole("link", { name: /subscriptions/i }).click();
    await expect(page.getByRole("heading", { name: /software subscriptions/i })).toBeVisible();
    await expect(page.getByText("Microsoft 365 Business Premium")).toBeVisible();

    if (SCREENSHOT_DIR) {
      await page.screenshot({ path: `${SCREENSHOT_DIR}/subscription-list.png`, fullPage: true });
    }

    await page.getByRole("link", { name: "Figma Organization" }).click();
    await expect(page.getByText("Monthly Equivalent")).toBeVisible();
    await expect(page.getByText("Renewal History")).toBeVisible();

    if (SCREENSHOT_DIR) {
      await page.screenshot({ path: `${SCREENSHOT_DIR}/subscription-detail.png`, fullPage: true });
    }

    // 6. Employees, Reports, Cost Optimization, Notifications, Settings
    await page.getByRole("link", { name: /^employees$/i }).click();
    await expect(page.getByRole("heading", { name: /employee directory/i })).toBeVisible();
    await expect(page.getByText("EMP-1001")).toBeVisible();

    await page.getByRole("link", { name: /^reports$/i }).click();
    await expect(page.getByRole("heading", { name: /executive reports/i })).toBeVisible();

    await page.getByRole("link", { name: /cost optimization/i }).click();
    await expect(page.getByRole("heading", { name: /cost optimization & governance/i })).toBeVisible();

    await page.getByRole("link", { name: /^notifications$/i }).click();
    await expect(page.getByRole("heading", { name: /notification center/i })).toBeVisible();

    await page.getByRole("link", { name: /^settings$/i }).click();
    await expect(page.getByRole("heading", { name: /settings & governance/i })).toBeVisible();
  });
});
