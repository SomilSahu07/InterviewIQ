import { test, expect } from "@playwright/test";
test.use({ viewport: { width: 390, height: 844 } });
test("password visibility preserves input without submitting", async ({
  page,
}) => {
  for (const mode of ["login", "register", "reset"]) {
    await page.goto("/access?mode=" + mode);
    const field = page.locator("input[name=password]");
    await expect(field).toHaveAttribute("type", "password");
    await field.fill("example only");
    await page.getByRole("button", { name: /Show .*password/i }).click();
    await expect(field).toHaveAttribute("type", "text");
    await page.getByRole("button", { name: /Hide .*password/i }).click();
    await expect(field).toHaveAttribute("type", "password");
    await expect(field).toHaveValue("example only");
  }
});
test("workspace recovers from a temporary gateway failure", async ({
  page,
}) => {
  let count = 0;
  await page.route("**/api/v1/profile", (route) =>
    route.fulfill(
      ++count === 1
        ? { status: 503, body: "starting" }
        : { status: 401, json: {} },
    ),
  );
  await page.goto("/");
  await expect(page.getByText(/Sign in to save interviews/)).toBeVisible();
  expect(count).toBe(2);
});
test("guide appears during a delayed hint and grading stays available", async ({
  page,
}) => {
  await page.route("**/python-grid/feedback", async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 5000));
    await route.fulfill({ status: 503 });
  });
  await page.goto("/ai-practice");
  await page.getByText("Get a Gemini hint").click();
  await expect(page.getByText("Practice guide")).toBeVisible();
  await page.getByRole("radio").first().check();
  await page.getByText("Check answer", { exact: true }).click();
  await expect(page.getByText("Explain my choice")).toBeEnabled();
});
