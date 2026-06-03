"""Train three classifiers on the Iris dataset and export deterministic JSON.

Every number written to ``results.json`` is produced by a real ``fit`` ->
``predict`` cycle on the genuine ``sklearn.datasets.load_iris`` data. The
output is fully deterministic (all randomness is seeded and floats are rounded
to a fixed precision) so regenerating the file yields a byte-identical result.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.base import ClassifierMixin
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

# Single, repo-wide random seed for every stochastic operation.
RANDOM_STATE = 42
TEST_SIZE = 0.3
# Decimal places for every float written to JSON. Rounding removes
# platform-dependent floating-point noise and keeps the file byte-stable.
FLOAT_NDIGITS = 6

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = REPO_ROOT / "web" / "public" / "results.json"

# (identifier, human-readable label). Order is the deterministic tie-break.
_MODEL_SPECS: tuple[tuple[str, str], ...] = (
    ("logistic_regression", "Logistic Regression"),
    ("decision_tree", "Decision Tree"),
    ("random_forest", "Random Forest"),
)


def build_models() -> dict[str, ClassifierMixin]:
    """Instantiate the three classifiers, seeded where applicable."""
    return {
        "logistic_regression": LogisticRegression(
            max_iter=1000, random_state=RANDOM_STATE
        ),
        "decision_tree": DecisionTreeClassifier(random_state=RANDOM_STATE),
        "random_forest": RandomForestClassifier(
            n_estimators=200, random_state=RANDOM_STATE
        ),
    }


def _round(value: float) -> float:
    return round(float(value), FLOAT_NDIGITS)


def _evaluate_model(
    name: str,
    display_name: str,
    model: ClassifierMixin,
    x_train: np.ndarray,
    x_test: np.ndarray,
    y_train: np.ndarray,
    y_test: np.ndarray,
    class_names: list[str],
) -> tuple[dict[str, Any], np.ndarray]:
    """Fit ``model`` and compute every metric on the held-out test set.

    Returns the JSON-ready model record alongside the raw integer-coded
    predictions (used to build the top-level prediction list for the best
    model).
    """
    model.fit(x_train, y_train)
    y_pred = model.predict(x_test)

    labels = list(range(len(class_names)))
    accuracy = accuracy_score(y_test, y_pred)
    precision_macro, recall_macro, f1_macro, _ = precision_recall_fscore_support(
        y_test, y_pred, labels=labels, average="macro", zero_division=0
    )
    prec, rec, f1, support = precision_recall_fscore_support(
        y_test, y_pred, labels=labels, average=None, zero_division=0
    )
    matrix = confusion_matrix(y_test, y_pred, labels=labels)

    importance = permutation_importance(
        model,
        x_test,
        y_test,
        n_repeats=30,
        random_state=RANDOM_STATE,
    )

    per_class = [
        {
            "class_name": class_names[i],
            "precision": _round(prec[i]),
            "recall": _round(rec[i]),
            "f1": _round(f1[i]),
            "support": int(support[i]),
        }
        for i in labels
    ]

    record: dict[str, Any] = {
        "name": name,
        "display_name": display_name,
        "accuracy": _round(accuracy),
        "precision_macro": _round(precision_macro),
        "recall_macro": _round(recall_macro),
        "f1_macro": _round(f1_macro),
        "confusion_matrix": [[int(v) for v in row] for row in matrix],
        "per_class": per_class,
        "feature_importances": [_round(v) for v in importance.importances_mean],
    }
    return record, y_pred


def train() -> dict[str, Any]:
    """Run the full pipeline and return the JSON-ready results dictionary."""
    iris = load_iris()
    x = iris.data
    y = iris.target
    feature_names = [str(name) for name in iris.feature_names]
    class_names = [str(name) for name in iris.target_names]

    indices = np.arange(x.shape[0])
    idx_train, idx_test = train_test_split(
        indices,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )
    x_train, x_test = x[idx_train], x[idx_test]
    y_train, y_test = y[idx_train], y[idx_test]

    models: list[dict[str, Any]] = []
    predictions_by_model: dict[str, np.ndarray] = {}
    instances = build_models()
    for name, display_name in _MODEL_SPECS:
        record, y_pred = _evaluate_model(
            name,
            display_name,
            instances[name],
            x_train,
            x_test,
            y_train,
            y_test,
            class_names,
        )
        models.append(record)
        predictions_by_model[name] = y_pred

    # best_model = highest accuracy; ties broken by train order (first wins).
    best_name = models[0]["name"]
    best_accuracy = models[0]["accuracy"]
    for record in models[1:]:
        if record["accuracy"] > best_accuracy:
            best_accuracy = record["accuracy"]
            best_name = record["name"]

    best_pred = predictions_by_model[best_name]
    predictions = [
        {
            "index": int(idx_test[i]),
            "y_true": class_names[int(y_test[i])],
            "y_pred": class_names[int(best_pred[i])],
            "correct": bool(int(y_test[i]) == int(best_pred[i])),
        }
        for i in range(len(idx_test))
    ]

    return {
        "dataset": {
            "name": "iris",
            "n_samples": int(x.shape[0]),
            "n_train": int(idx_train.shape[0]),
            "n_test": int(idx_test.shape[0]),
            "feature_names": feature_names,
            "class_names": class_names,
        },
        "models": models,
        "best_model": best_name,
        "predictions": predictions,
    }


def write_results(results: dict[str, Any], output_path: Path) -> None:
    """Serialize ``results`` deterministically (stable order, trailing newline)."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(results, indent=2, ensure_ascii=False, sort_keys=True)
    output_path.write_text(text + "\n", encoding="utf-8")


def resolve_output_path(argv: list[str]) -> Path:
    """Determine the output path from argv[1] or the RESULTS_PATH env var."""
    if len(argv) > 1:
        return Path(argv[1])
    env_path = os.environ.get("RESULTS_PATH")
    if env_path:
        return Path(env_path)
    return DEFAULT_OUTPUT


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
    output_path = resolve_output_path(argv)
    results = train()
    write_results(results, output_path)
    print(f"Wrote results for {len(results['models'])} models to {output_path}")
    print(f"best_model = {results['best_model']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
