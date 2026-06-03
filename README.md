# Iris Classification Dashboard

This trains three scikit-learn models on the Iris dataset and shows how they did
in a small React dashboard. The Python side does the training and writes one JSON
file. The frontend reads that file and draws the charts. That's the whole thing.

Live: https://iris-dashboard-q5j.pages.dev

## Running it

You need Python 3.12+, Node 20+, and make.

The first time, just run:

    make

That wipes any old state, installs everything (a Python venv, the npm packages,
and a Playwright browser), trains the models, builds the frontend, and runs every
check. It takes a few minutes, mostly because of the installs.

After that, the commands I actually use day to day:

- `make dev` starts the dev server on http://localhost:5173
- `make train` re-runs the models and rewrites the results JSON
- `make verify` runs all the checks

`make verify` is the important one. If it passes from a clean git tree, the project
is good. If it fails, something is actually broken. I never weakened a check just to
make it go green.

## Design Decisions

**One JSON file is the only thing connecting the two halves.** The models write
`web/public/results.json` and the dashboard reads it. There's no API, no database,
and no server. That keeps the two sides independent, and it means the dashboard is
just static files I can throw on Cloudflare Pages.

**The schema is defined once.** `ml/schema.py` is the source of truth for the JSON
shape. `ml/validate.py` checks the output against it, and `web/src/types.ts` mirrors
it on the frontend. If the two sides ever drift apart, validation or the TypeScript
compiler catches it.

**Everything is deterministic.** Every random thing is seeded and the floats are
rounded, so regenerating the JSON gives a byte-for-byte identical file. That's why
one of the checks is "is the git tree still clean after regenerating." If the
committed results don't match a fresh run, the build fails. Anything that genuinely
can't be deterministic, like timestamps, goes in a gitignored file instead.

**Nothing is hardcoded.** Every number comes from a real fit and predict on the
actual dataset. There's a test that recomputes the accuracy and confusion matrix
straight from the stored predictions and checks they match, so if I'd faked a
number it would fail.

**The frontend is deliberately boring.** It's just React function components with
local state. There's no router because it's one page, and no state library because
there's barely any state. Recharts draws the bar charts, and the confusion matrix is
a plain CSS grid so I didn't need a heatmap library. I went with permutation
importance so all three models are compared the same way, instead of leaning on each
model's own importance quirks.

**Accessibility is a check, not a nice-to-have.** The confusion-matrix colors stay
light enough that the text always has enough contrast, and the end-to-end test runs
axe and fails on any serious issue.

## Layout

- `ml/` has the schema, training script, validator, and tests
- `web/` has the React + TypeScript dashboard and its end-to-end test
- `Makefile` wires up install, train, build, verify, dev, and clean
