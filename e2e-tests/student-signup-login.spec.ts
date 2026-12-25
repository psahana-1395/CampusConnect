import { test, expect } from "@playwright/test";

test("student registers, signs in, and reaches their dashboard", async ({ page }) => {
  const serial = String(Date.now()).slice(-4);
  const collegeId = `26SUUBECS${serial}`;
  const email = `campusconnect-${serial}@example.edu`;
  const password = "campus-demo-password-2026";

  await page.goto("/register/student");
  await page.getByLabel("Full name").fill("E2E Student");
  await page.getByLabel("SRN / Employee ID").fill(collegeId);
  await page.getByLabel("College email").fill(email);
  await page.getByLabel("Department").fill("Engineering");
  await page.getByLabel("Branch").selectOption("CS");
  await page.getByLabel("Joining year").fill("2026");
  await page.getByLabel("Semester / year").fill("Semester 1");
  await page.getByLabel("Contact number").fill("9876543210");
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByLabel("Confirm password").fill(password);
  await page.getByRole("button", { name: "Create account" }).click();

  await expect(page.getByText("Account created. Sign in to discover campus events.")).toBeVisible();
  await page.getByLabel("College ID").fill(collegeId);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("heading", { name: "Good to see you, E2E." })).toBeVisible();
});
