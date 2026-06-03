import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "node:path";

const SCREENSHOT_PATH = path.join(
  process.cwd(),
  "..",
  "artifacts",
  "dashboard.png",
);

const REQUIRED_TESTIDS = [
  "metric-accuracy",
  "metric-precision",
  "metric-recall",
  "metric-f1",
  "model-selector",
  "accuracy-chart",
  "confusion-matrix",
  "feature-importance-chart",
];

test("dashboard renders, is interactive, accessible, and error-free", async ({
  page,
}) => {
  const consoleErrors: string[] = [];
  const failedRequests: string[] = [];

  page.on("console", (msg) => {
    if (msg.type() === "error") {
      consoleErrors.push(msg.text());
    }
  });
  page.on("pageerror", (error) => {
    consoleErrors.push(error.message);
  });
  page.on("requestfailed", (request) => {
    failedRequests.push(
      `${request.url()} (${request.failure()?.errorText ?? "unknown"})`,
    );
  });

  await page.goto("/");

  // All required regions render.
  for (const testid of REQUIRED_TESTIDS) {
    await expect(page.getByTestId(testid)).toBeVisible();
  }

  // Accuracy chart compares all three models (>= 3 bars).
  const accuracyBars = page.locator(
    '[data-testid="accuracy-chart"] .recharts-bar-rectangle',
  );
  await expect(accuracyBars).toHaveCount(3);

  // Confusion matrix has exactly 9 value cells.
  await expect(page.getByTestId("cm-cell")).toHaveCount(9);

  // Feature-importance chart has one bar per feature (>= 4).
  const importanceBars = page.locator(
    '[data-testid="feature-importance-chart"] .recharts-bar-rectangle',
  );
  await expect(importanceBars).toHaveCount(4);

  // Switching the model updates the rendered metric values.
  const accuracyCard = page.getByTestId("metric-accuracy");
  const initialAccuracy = (await accuracyCard.textContent())?.trim();
  expect(initialAccuracy).toBeTruthy();

  await page.getByTestId("model-selector").selectOption("random_forest");
  await expect
    .poll(async () => (await accuracyCard.textContent())?.trim())
    .not.toBe(initialAccuracy);

  // Switching back restores the original value (proves data-driven rendering).
  await page.getByTestId("model-selector").selectOption("logistic_regression");
  await expect
    .poll(async () => (await accuracyCard.textContent())?.trim())
    .toBe(initialAccuracy);

  // Accessibility: zero critical/serious axe violations.
  const accessibility = await new AxeBuilder({ page }).analyze();
  const seriousViolations = accessibility.violations.filter(
    (violation) =>
      violation.impact === "critical" || violation.impact === "serious",
  );
  expect(
    seriousViolations,
    `axe violations: ${JSON.stringify(seriousViolations, null, 2)}`,
  ).toEqual([]);

  // Full-page screenshot used as the human-facing evidence artifact.
  await page.screenshot({ path: SCREENSHOT_PATH, fullPage: true });

  // No console errors and no failed network requests during the session.
  expect(consoleErrors, `console errors: ${consoleErrors.join("; ")}`).toEqual(
    [],
  );
  expect(
    failedRequests,
    `failed requests: ${failedRequests.join("; ")}`,
  ).toEqual([]);
});
