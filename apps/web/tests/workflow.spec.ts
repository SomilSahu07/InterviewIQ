import { randomUUID } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { test, expect, type Page } from "@playwright/test";

const api = "/api/v1";
const workspace = (section: string) => "/workspace?section=" + section;
const accounts = process.env.DEMO_DIR || path.resolve("../../.data/demo");

async function signIn(page: Page, email: string, password: string) {
  await page.goto("/access?mode=login");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL(/\/workspace/);
}

async function demoLogin(page: Page, role: "faculty" | "admin") {
  const [email, password] = readFileSync(
    path.join(accounts, role + ".txt"),
    "utf8",
  )
    .trim()
    .split(/\r?\n/);
  const response = await page.request.post(api + "/auth/login", {
    data: { email, password },
  });
  expect(response.status()).toBe(200);
}

test("student registration, resume, job, adaptive practice and progress", async ({
  page,
  browser,
}) => {
  const email = "learner-" + randomUUID() + "@example.org";
  const password = randomUUID();
  const uncaught: string[] = [];
  page.on("pageerror", (error) => uncaught.push(error.message));
  const providerStatus = await page.request.get(api + "/providers");
  expect(providerStatus.ok()).toBeTruthy();
  const providers = await providerStatus.json();
  expect(providers.assessment).toBe("DEMO");
  expect(providers.code_execution).toBe("UNAVAILABLE");

  await page.goto("/access?mode=register");
  await page.getByLabel("Name", { exact: true }).fill("Synthetic Learner");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL(/\/workspace/);
  try {
    await expect(
      page.getByText("Practice readiness", { exact: true }),
    ).toBeVisible();
    expect((await page.request.get(api + "/admin")).status()).toBe(403);
    expect((await page.request.get(api + "/faculty")).status()).toBe(403);
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page).toHaveURL(/\/$/);
    await signIn(page, email, password);

    // Construct a text-based document in memory using Chromium's PDF renderer.
    const document = await browser.newPage();
    await document.setContent(
      "<h2>Education</h2><p>B.Tech in Computer Science</p><h2>Skills</h2><p>Python</p><h2>Projects</h2><p>Built a Python inventory tracker and reduced lookup time by 30 percent.</p>",
    );
    const buffer = await document.pdf();
    await document.close();
    await page.goto(workspace("resumes"));
    await page.locator('input[type="file"]').setInputFiles({
      name: "synthetic.pdf",
      mimeType: "application/pdf",
      buffer,
    });
    await page.getByRole("button", { name: "Analyze resume" }).click();
    await expect(
      page.getByRole("heading", { name: "Your analysis" }),
    ).toBeVisible();
    await expect(
      page.getByText("Python", { exact: true }).first(),
    ).toBeVisible();
    const pdf = page.waitForEvent("download");
    await page.getByRole("link", { name: "Download PDF" }).click();
    expect((await pdf).suggestedFilename()).toMatch(/\.pdf$/);

    await page.goto(workspace("jobs"));
    await page.getByLabel(/Job title/).fill("Graduate engineer");
    await page
      .getByLabel("Job description text")
      .fill("Required Python. Preferred Docker.");
    await page.getByRole("button", { name: "Compare requirements" }).click();
    await expect(
      page.getByRole("heading", { name: "Requirement coverage" }),
    ).toBeVisible();
    await expect(page.getByText("66.7%", { exact: true })).toBeVisible();
    await expect(page.getByText(/preferred · missing/i)).toBeVisible();

    await practiceInterview(page);
    await page.goto(workspace("overview"));
    await expect(
      page.getByRole("img", { name: /Interview scores/ }),
    ).toBeVisible();
    await page.goto(workspace("roadmap"));
    const first = page.getByRole("checkbox").first();
    const saved = page.waitForResponse(
      (res) =>
        res.request().method() === "PATCH" && res.url().includes("/roadmap/"),
    );
    await first.check();
    expect((await saved).ok()).toBeTruthy();
    await expect(first).toBeChecked();
    await page.reload();
    await expect(page.getByRole("checkbox").first()).toBeChecked();
    await page.getByRole("button", { name: "30 days" }).click();
    await expect(page.getByRole("checkbox")).toHaveCount(30);

    await page.goto(workspace("coding"));
    await expect(page.getByText(/Execution unavailable/)).toBeVisible();
    await expect(
      page.getByRole("button", { name: "Submit solution" }),
    ).toBeDisabled();
    await expect(page.locator(".monaco-editor").first()).toBeVisible({
      timeout: 30_000,
    });
    const catalogue = await (
      await page.request.get(api + "/coding/problems")
    ).json();
    const submission = await page.request.post(api + "/coding/submissions", {
      data: {
        problem_id: catalogue[0].id,
        language: "python",
        code: "print(1)",
      },
    });
    expect(submission.status()).toBe(503);
    expect(uncaught).toEqual([]);
  } finally {
    await page.request.delete(api + "/profile", { data: { password } });
  }
});

test("faculty assigns a fixed question and exports only cohort results", async ({
  page,
}) => {
  test.skip(
    !existsSync(path.join(accounts, "faculty.txt")),
    "Run seed-demo to exercise faculty and administrator roles.",
  );
  await demoLogin(page, "faculty");
  await page.goto(workspace("faculty"));
  await page.getByRole("button", { name: "Assign assessment" }).click();
  const title = "Synthetic assessment " + randomUUID().slice(0, 8);
  await page.getByLabel("Assessment title").fill(title);
  await page.getByLabel("Category").selectOption("Python");
  await page.getByLabel("Difficulty").selectOption("Beginner");
  await page
    .getByLabel(/Deadline/)
    .fill(new Date(Date.now() + 3 * 86400000).toISOString().slice(0, 16));
  await page.getByRole("checkbox").first().check();
  const creation = page.waitForResponse(
    (res) =>
      res.url().endsWith("/faculty/assignments") &&
      res.request().method() === "POST",
  );
  await page.getByRole("button", { name: "Assign to cohort" }).click();
  const response = await creation;
  expect(response.status()).toBe(201);
  const assigned = await response.json();
  try {
    await page.getByText(title, { exact: true }).click();
    await expect(
      page.getByText("Assessment results", { exact: true }),
    ).toBeVisible();
    const csv = page.waitForEvent("download");
    await page.getByRole("link", { name: "Download CSV" }).click();
    expect((await csv).suggestedFilename()).toMatch(/\.csv$/);
    expect((await page.request.get(api + "/admin")).status()).toBe(403);
  } finally {
    await page.request.delete(api + "/faculty/assignments/" + assigned.id);
  }
  await demoLogin(page, "admin");
  await page.goto(workspace("admin"));
  await page.getByRole("button", { name: "Operations" }).click();
  await expect(
    page.getByRole("heading", { name: "Service health" }),
  ).toBeVisible();
  await expect(page.getByText("Database", { exact: true })).toBeVisible();
});

test("mobile landing and registration fit a narrow viewport", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const route of ["/", "/access?mode=register"]) {
    await page.goto(route);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    const size = await page.evaluate(() => ({
      width: document.documentElement.clientWidth,
      scroll: document.documentElement.scrollWidth,
    }));
    expect(size.scroll).toBeLessThanOrEqual(size.width + 1);
  }
});

async function practiceInterview(page: Page) {
  await page.goto(workspace("interviews"));
  await page.getByLabel("Interview type").selectOption("Resume-Based");
  await page.getByLabel("Starting difficulty").selectOption("Intermediate");
  await page.getByLabel("Number of questions").fill("2");
  await page.getByRole("button", { name: "Start interview" }).click();
  await expect(page.getByText("Question 1 of 2")).toBeVisible();
  await page
    .getByRole("textbox", { name: "Your answer", exact: true })
    .fill("I am unsure.");
  await page.reload();
  await expect(
    page.getByRole("textbox", { name: "Your answer", exact: true }),
  ).toHaveValue("I am unsure.");
  await page.getByRole("button", { name: "Submit answer" }).click();
  await expect(page.getByText("Question 2 of 2")).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole("heading", { name: /You mentioned .*I am unsure/i }),
  ).toBeVisible();
  await expect(page.getByText("Rubric breakdown")).toBeVisible();
  await expect(page.getByText(/DEMO · local rubric/)).toBeVisible();
  await page
    .getByRole("textbox", { name: "Your answer", exact: true })
    .fill(
      "I measured lookup time before and after a design change. One limitation was the size of the test set.",
    );
  await page.getByRole("button", { name: "Submit answer" }).click();
  await expect(
    page.getByRole("heading", { name: "Interview completed" }),
  ).toBeVisible();
  const report = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download report" }).click();
  const artifact = await report;
  expect(artifact.suggestedFilename()).toMatch(/\.pdf$/);
  expect((await artifact.createReadStream()).readable).toBe(true);
}

test("recording uses a synthetic microphone and offers text when transcription is unavailable", async ({
  page,
}) => {
  const password = randomUUID();
  const provider = await (await page.request.get(api + "/providers")).json();
  expect(provider.transcription).toBe("UNAVAILABLE");
  const response = await page.request.post(api + "/auth/register", {
    data: {
      name: "Voice fixture",
      email: randomUUID() + "@example.org",
      password,
    },
  });
  expect(response.status()).toBe(201);
  try {
    await page.context().grantPermissions(["microphone"]);
    await page.goto(workspace("interviews"));
    await page.getByLabel("Answer mode").selectOption("Voice");
    await page.getByLabel("Number of questions").fill("1");
    await page.getByRole("button", { name: "Start interview" }).click();
    await page.getByRole("button", { name: "Record answer" }).click();
    await page.getByRole("button", { name: /Stop recording · [1-9]/ }).click();
    await expect(page.locator("audio")).toBeVisible();
    await page.getByRole("button", { name: "Transcribe with OpenAI" }).click();
    await expect(page.getByText(/Transcription unavailable/)).toBeVisible();
    await page.getByRole("button", { name: "Delete recording" }).click();
    await expect(page.locator("audio")).toHaveCount(0);
    await page
      .getByRole("textbox", { name: "Your answer" })
      .fill("Two references can point to a mutable object.");
    await page.getByRole("button", { name: "Submit answer" }).click();
    await expect(
      page.getByRole("heading", { name: "Interview completed" }),
    ).toBeVisible();
  } finally {
    await page.request.delete(api + "/profile", { data: { password } });
  }
});
