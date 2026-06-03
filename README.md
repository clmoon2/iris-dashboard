# Iris Classification Dashboard

An end-to-end, fully verified project that trains three scikit-learn classifiers
on the classic [Iris dataset](https://scikit-learn.org/stable/datasets/toy_dataset.html#iris-dataset),
exports the results to a deterministic JSON file, and renders them in a clean
React + TypeScript dashboard.

There is no backend, database, router, or state library — the dashboard is a
static single page that fetches one JSON file at runtime. All of the rigor lives
in the verification harness (`make verify`), not in application surface area.

## What it does

- **`ml/`** — loads Iris via `sklearn.datasets.load_iris`, does a stratified
  70/30 split (`random_state=42`), trains **Logistic Regression**, **Decision
  Tree**, and **Random Forest**, and computes accuracy, macro
  precision/recall/F1, a 3×3 confusion matrix, per-class metrics, and permutation
  feature importances on the held-out test set. Output is written to
  `web/public/results.json`.
- **`web/`** — a Vite + React + TypeScript dashboard with metric cards, a model
  selector, a Recharts accuracy comparison, a CSS-grid confusion-matrix heatmap,
  and a Recharts feature-importance chart.

## Prerequisites

- Python 3.12+
- Node.js 20+ and npm
- `make`, `git`, and a POSIX shell (Linux/macOS)

The first build downloads Python wheels, npm packages, and a Playwright Chromium
browser, so an internet connection is required for `make install`.

## Commands

```bash
make            # default: clean -> install -> train -> build -> verify
make install    # create .venv, install pinned deps, npm ci, Playwright chromium
make train      # regenerate web/public/results.json from real model fits
make build      # production frontend build (web/dist)
make verify     # run every quality gate (the sole definition of "done")
make dev        # start the Vite dev server for local development
make clean      # remove venv, node_modules, dist, artifacts, regenerable JSON
```

A fresh machine only needs:

```bash
make            # runs the whole pipeline and all gates
```

To re-run just the gates after `make install`:

```bash
make verify
```

The dev server (`make dev`) serves the dashboard at http://localhost:5173 and
reads the committed `web/public/results.json`.

## The `results.json` contract

`ml/schema.py` is the **single source of truth** for the JSON shape;
`web/src/types.ts` mirrors it and `ml/validate.py` enforces it. The file is
**deterministic** — every random operation is seeded and floats are rounded to a
fixed precision, so regenerating it produces a byte-identical file (the
clean-tree gate depends on this). Top-level shape:

| Key           | Description                                                            |
| ------------- | ---------------------------------------------------------------------- |
| `dataset`     | name, sample counts (`n_samples`/`n_train`/`n_test`), feature & class names |
| `models`      | array of 3 models, each with metrics, a 3×3 `confusion_matrix`, per-class metrics, and `feature_importances` aligned to `feature_names` |
| `best_model`  | identifier of the highest-accuracy model (ties broken by train order)  |
| `predictions` | per-test-sample `{index, y_true, y_pred, correct}` for the best model  |

Quality floors enforced by `validate.py` and the tests: best model accuracy
≥ 0.93, every model ≥ 0.85, each confusion-matrix row sums to that class's
support, and `len(predictions) == n_test`.

No number is hardcoded. The test suite recomputes accuracy and the confusion
matrix directly from the stored `predictions` and asserts they match the stored
metrics, so fabricated data is detectable.

## Verification gates

`make verify` regenerates `results.json` and then runs, failing on any one:

1. `ruff check ml` + `ruff format --check ml`
2. `mypy ml`
3. `pytest` with coverage ≥ 90% (includes determinism + no-fabrication tests)
4. `python ml/validate.py` (schema, accuracy floors, matrix shapes/sums)
5. ESLint (`--max-warnings 0`), Prettier `--check`, `tsc --noEmit`
6. `npm ci` (lockfile consistency) + `vite build`
7. Playwright + axe-core e2e against the production build (render assertions,
   model-switch interactivity, zero console errors, zero failed requests, zero
   critical/serious accessibility violations) + a full-page screenshot
8. README doc check
9. Clean-tree check (`git status --porcelain` empty)

See [VERIFICATION.md](./VERIFICATION.md) for the gate-by-gate evidence.

## Deployment (Cloudflare Pages)

The dashboard is a static site, so it deploys to **Cloudflare Pages** with no
server. It serves at the root of the Pages domain
(`https://iris-dashboard.pages.dev`), so the runtime `fetch('/results.json')` and
asset paths work unchanged.

**One-off deploy from your machine** (after `wrangler login` or with
`CLOUDFLARE_API_TOKEN`/`CLOUDFLARE_ACCOUNT_ID` exported):

```bash
make build              # produce web/dist
cd web && npm run deploy # wrangler pages deploy dist --project-name=iris-dashboard
```

**Automated deploy** is wired in `.github/workflows/deploy.yml`: every push to
`master` builds the site and deploys it to Cloudflare Pages. It requires two
repository secrets — `CLOUDFLARE_API_TOKEN` (with the *Cloudflare Pages: Edit*
permission) and `CLOUDFLARE_ACCOUNT_ID`.

## Design Decisions

- **JSON as the only interface.** The ML side writes one file; the frontend
  reads it. No API server, database, or build-time coupling — this keeps the two
  halves independently testable and the app trivially deployable as static files.
- **Single source of truth for the schema.** `ml/schema.py` defines the JSON
  Schema; `validate.py` enforces it and `types.ts` mirrors it. Drift between the
  producer and consumer is caught by validation and `tsc`.
- **Determinism over timestamps.** `results.json` contains only computed,
  reproducible content. Run metadata (timestamps) goes to the gitignored
  `artifacts/run-meta.json`, so regeneration never dirties the tree.
- **Permutation importance for all models.** `sklearn.inspection.permutation_importance`
  gives a model-agnostic importance measure, so Logistic Regression, Decision
  Tree, and Random Forest are compared on equal footing.
- **Minimal frontend.** React function components with local `useState`/`useEffect`
  only — no router or global state library, because a single page reading a
  single file needs neither. Recharts handles the bar charts; the confusion
  matrix is a plain CSS grid (no heatmap dependency).
- **Accessibility is a gate, not an afterthought.** The confusion-matrix color
  ramp stays light enough to keep text contrast ≥ 4.5:1, and axe-core runs in CI
  with zero tolerance for critical/serious issues.

## Project layout

```
ml/      schema.py, train.py, validate.py, tests/   (Python pipeline)
web/     React + TypeScript dashboard, e2e/         (Vite app + Playwright)
Makefile install / train / build / verify / dev / clean
```
