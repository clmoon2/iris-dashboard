# Iris ML + Dashboard -- build, train, and verify.
# Every recipe fails loudly: any non-zero command aborts the target.

SHELL := bash
.SHELLFLAGS := -eu -o pipefail -c

# Repo root on PYTHONPATH so `python ml/<file>.py` can import the `ml` package.
export PYTHONPATH := $(CURDIR)

VENV := .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
RESULTS := web/public/results.json

.DEFAULT_GOAL := all
.PHONY: all install train build verify dev clean

## all: full pipeline from a clean tree.
all: clean install train build verify

## install: hermetic Python venv + frontend deps + Playwright chromium.
install:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r ml/requirements.txt
	cd web && npm ci
	cd web && npx playwright install --with-deps chromium

## train: real fit -> predict -> deterministic results.json.
train:
	mkdir -p artifacts
	$(PY) ml/train.py $(RESULTS)
	printf '{"generated_by":"make train","results":"%s"}\n' "$(RESULTS)" > artifacts/run-meta.json

## build: production frontend build.
build:
	cd web && npm run build

## dev: local dev server.
dev:
	cd web && npm run dev

## verify: the omnibus gate. Regenerates results.json, then runs every check.
## Any single failure fails the whole target (set -euo pipefail).
verify:
	mkdir -p artifacts
	@echo "==> regenerate results.json (deterministic)"
	$(PY) ml/train.py $(RESULTS)
	@echo "==> [1] ruff check"
	$(PY) -m ruff check ml
	@echo "==> [2] ruff format --check"
	$(PY) -m ruff format --check ml
	@echo "==> [3] mypy"
	$(PY) -m mypy ml --ignore-missing-imports
	@echo "==> [4] pytest + coverage (>=90%)"
	$(PY) -m pytest ml/tests --cov=ml --cov-report=term-missing --cov-fail-under=90
	@echo "==> [5] validate.py (schema + floors + shapes)"
	$(PY) ml/validate.py $(RESULTS)
	@echo "==> [6] eslint (--max-warnings 0)"
	cd web && npm run lint
	@echo "==> [7] prettier --check"
	cd web && npm run format:check
	@echo "==> [8] tsc --noEmit"
	cd web && npm run typecheck
	@echo "==> [9] npm ci (lockfile consistency)"
	cd web && npm ci
	@echo "==> [10] vite build"
	cd web && npm run build
	@echo "==> [11] playwright e2e + screenshot"
	cd web && npm run e2e
	test -f artifacts/dashboard.png
	@echo "==> [12] doc check"
	grep -q "Design Decisions" README.md
	grep -q "make verify" README.md
	grep -q "make dev" README.md
	grep -Eq "(^|[^a-z])make([^a-z]|$$)" README.md
	@echo "==> [13] clean-tree check"
	@if [ -n "$$(git status --porcelain)" ]; then \
		echo "FAIL: working tree is dirty after verify:"; \
		git status --porcelain; \
		exit 1; \
	fi
	@echo "==> ALL GATES PASSED"

## clean: remove all generated / regenerable artifacts.
clean:
	rm -rf $(VENV)
	rm -rf web/node_modules web/dist web/playwright-report web/test-results
	rm -rf artifacts
	rm -f .coverage
	rm -f $(RESULTS)
