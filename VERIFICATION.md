# Verification Evidence

This document is the human-facing proof that every gate in the Definition of
Done passes. It is regenerated when the build is complete. The sole arbiter of
"done" is `make verify` exiting `0` from a clean working tree.

## Gate-by-gate results (`make verify`)

`make verify` first regenerates `web/public/results.json`, then runs each gate
below under `set -euo pipefail`; any single failure fails the whole target.

| #   | Gate                                | Exact command                                                          | Result |
| --- | ----------------------------------- | ---------------------------------------------------------------------- | ------ |
| 1   | Lint (Python)                       | `ruff check ml`                                                        | PASS   |
| 2   | Format (Python)                     | `ruff format --check ml`                                              | PASS   |
| 3   | Types (Python)                      | `mypy ml --ignore-missing-imports`                                    | PASS   |
| 4   | Tests + coverage ≥ 90%              | `pytest ml/tests --cov=ml --cov-report=term-missing --cov-fail-under=90` | PASS (27 tests, 94.94%) |
| 5   | Schema + floors + shapes            | `python ml/validate.py web/public/results.json`                       | PASS   |
| 6   | Lint (frontend), `--max-warnings 0` | `npm run lint`                                                        | PASS   |
| 7   | Format (frontend)                   | `npm run format:check`                                                | PASS   |
| 8   | Types (frontend)                    | `npm run typecheck` (`tsc --noEmit`)                                  | PASS   |
| 9   | Lockfile consistency                | `npm ci`                                                             | PASS   |
| 10  | Production build                    | `npm run build` (`tsc --noEmit && vite build`)                       | PASS   |
| 11  | E2E + a11y + screenshot             | `npm run e2e` (Playwright + axe-core)                                | PASS   |
| 12  | Doc check                           | `grep` for required README sections/commands                          | PASS   |
| 13  | Clean-tree check                    | `git status --porcelain` is empty                                     | PASS   |

The end-to-end e2e test (`web/e2e/dashboard.spec.ts`) asserts, against the
**production build** served by `vite preview`:

- all eight required `data-testid` regions are visible;
- the accuracy chart renders exactly 3 bars (all three models);
- the confusion matrix renders exactly 9 `cm-cell` value cells;
- the feature-importance chart renders exactly 4 bars (one per feature);
- switching the model selector changes the rendered metric values and switching
  back restores them (proves data-driven rendering, not static markup);
- **zero** console errors and **zero** failed network requests during load;
- **zero** critical/serious axe-core accessibility violations;
- a full-page screenshot is written to `artifacts/dashboard.png`.

## Model results

All numbers are computed by a real `fit` → `predict` on
`sklearn.datasets.load_iris` (stratified 70/30 split, `random_state=42`) and are
reproduced deterministically by `ml/train.py`.

| Model               | Test accuracy |
| ------------------- | ------------- |
| logistic_regression | 0.933333      |
| decision_tree       | 0.933333      |
| random_forest       | 0.911111      |

**`best_model` = `logistic_regression` (0.933333).** Logistic Regression and
Decision Tree tie at the top; the tie is broken deterministically by train order
(Logistic Regression is first), as enforced by both `train.py` and the
`best_model must be the model with the highest accuracy` check in `validate.py`.

The no-fabrication tests recompute accuracy and the confusion matrix directly
from the stored `predictions` array and assert they equal the stored metrics, so
none of these numbers can be hardcoded.

## Artifacts

- `artifacts/dashboard.png` — full-page Playwright screenshot of the working
  dashboard, produced by the e2e run in this build (gitignored).
- `artifacts/run-meta.json` — non-deterministic run metadata, kept out of
  `results.json` (gitignored).
- `web/public/results.json` — the deterministic, committed data contract.

## Whole-pipeline confirmation

- `make all` (`clean → install → train → build → verify`) exits `0` from a clean
  checkout.
- `artifacts/dashboard.png` exists after the run.
- `git status --porcelain` is empty (the committed `results.json` is
  byte-identical to a fresh regeneration).

## Note on `make verify`

`make verify` has not been weakened relative to the Definition of Done: it runs
every listed gate, preserves every threshold (coverage ≥ 90, best accuracy
≥ 0.93, each model ≥ 0.85, `--max-warnings 0`, zero console errors, zero failed
requests, zero critical/serious axe violations), and adds the clean-tree check.
No check is skipped, suppressed, or `|| true`-ed.
