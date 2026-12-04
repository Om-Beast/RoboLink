import { test, expect } from "@playwright/test";
test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await expect(
    page.getByText("Gateway connected", { exact: true }),
  ).toBeVisible();
});
test("C++ mission movement, emergency-stop latch and explicit recovery", async ({
  page,
}) => {
  await page.locator("select").selectOption("loading");
  await page
    .getByRole("button", { name: "Start mission", exact: true })
    .click();
  await expect(page.locator(".metric-grid")).toContainText("AUTONOMOUS");
  await expect(page.locator(".metric-grid")).toContainText("mission complete", {
    timeout: 15000,
  });
  await page.locator("select").selectOption("dock_b");
  await page
    .getByRole("button", { name: "Start mission", exact: true })
    .click();
  await page.getByRole("button", { name: "Emergency stop SPACE" }).click();
  await expect(page.locator(".metric-grid")).toContainText("EMERGENCY_STOP");
  await page
    .getByRole("button", { name: "Start mission", exact: true })
    .click();
  await expect(page.locator(".metric-grid")).toContainText("EMERGENCY_STOP");
  await page
    .getByRole("button", { name: "Reset safety latch", exact: true })
    .click();
  await expect(page.locator(".metric-grid")).toContainText("explicit reset");
});
test("mission preview requires approval", async ({ page }) => {
  await page
    .getByRole("button", { name: "Physical AI console", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Preview mission", exact: true })
    .click();
  await expect(
    page.getByText("Schema validated", { exact: true }),
  ).toBeVisible();
  await expect(page.locator("pre")).toContainText("deterministic");
  await page
    .getByRole("button", { name: "Approve and execute", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Mission control", exact: true })
    .click();
  await expect(page.locator(".metric-grid")).toContainText("AUTONOMOUS");
});
test("real benchmark and downloadable samples", async ({ page }) => {
  await page
    .getByRole("button", { name: "Performance lab", exact: true })
    .click();
  await page.locator("input[type=number]").fill("20");
  await page
    .getByRole("button", { name: "Run benchmark", exact: true })
    .click();
  await expect(
    page.getByText("completed", { exact: true }).first(),
  ).toBeVisible({ timeout: 10000 });
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("link", { name: "CSV", exact: true }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe("robolink-benchmark.csv");
});
test("heartbeat fault stops motion and requires recovery", async ({ page }) => {
  await page
    .getByRole("button", { name: "Start mission", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Fault injection", exact: true })
    .click();
  await page
    .getByRole("checkbox", { name: /Suppress browser heartbeats/ })
    .check();
  await page.getByRole("button", { name: "Apply faults", exact: true }).click();
  await expect(page.locator(".big-state")).toHaveText("COMMUNICATION_LOST", {
    timeout: 5000,
  });
  await page.getByRole("button", { name: "Clear faults", exact: true }).click();
  await page
    .getByRole("button", { name: "Robot controls", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Reset safety latch", exact: true })
    .click();
  await expect(page.getByRole("status")).toContainText("Acknowledged");
});
