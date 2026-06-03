"""Validate ``results.json`` against the schema and enforce quality floors.

Run as a script it exits non-zero on the first failure, making it usable as a
hard gate in ``make verify``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import jsonschema

from ml.schema import RESULTS_SCHEMA
from ml.train import DEFAULT_OUTPUT

# Quality floors. These are hard gates and must never be loosened.
BEST_ACCURACY_FLOOR = 0.93
PER_MODEL_ACCURACY_FLOOR = 0.85


class ValidationError(Exception):
    """Raised when ``results.json`` violates a structural or quality rule."""


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def validate_results(data: dict[str, Any]) -> None:
    """Validate ``data`` structurally and against every quality floor.

    Raises :class:`ValidationError` (or ``jsonschema.ValidationError``) on the
    first problem encountered.
    """
    jsonschema.validate(instance=data, schema=RESULTS_SCHEMA)

    dataset = data["dataset"]
    class_names = dataset["class_names"]
    n_test = dataset["n_test"]

    _check(
        dataset["n_train"] + dataset["n_test"] == dataset["n_samples"],
        "n_train + n_test must equal n_samples",
    )

    model_names = {model["name"] for model in data["models"]}
    _check(
        data["best_model"] in model_names,
        f"best_model {data['best_model']!r} is not among the trained models",
    )

    best_accuracy = max(model["accuracy"] for model in data["models"])
    _check(
        data["models"][_index_of_best(data)]["name"] == data["best_model"],
        "best_model must be the model with the highest accuracy",
    )
    _check(
        best_accuracy >= BEST_ACCURACY_FLOOR,
        f"best accuracy {best_accuracy} is below floor {BEST_ACCURACY_FLOOR}",
    )

    for model in data["models"]:
        name = model["name"]
        _check(
            model["accuracy"] >= PER_MODEL_ACCURACY_FLOOR,
            f"{name} accuracy {model['accuracy']} below floor "
            f"{PER_MODEL_ACCURACY_FLOOR}",
        )

        matrix = model["confusion_matrix"]
        _check(len(matrix) == len(class_names), f"{name}: matrix must be 3x3")
        support_by_class = {
            pc["class_name"]: pc["support"] for pc in model["per_class"]
        }
        for i, row in enumerate(matrix):
            _check(len(row) == len(class_names), f"{name}: matrix must be 3x3")
            row_sum = sum(row)
            class_name = class_names[i]
            _check(
                row_sum == support_by_class[class_name],
                f"{name}: confusion-matrix row {i} sums to {row_sum}, "
                f"expected support {support_by_class[class_name]}",
            )

        total_support = sum(pc["support"] for pc in model["per_class"])
        _check(
            total_support == n_test,
            f"{name}: per-class support sums to {total_support}, expected {n_test}",
        )

    _check(
        len(data["predictions"]) == n_test,
        f"predictions length {len(data['predictions'])} != n_test {n_test}",
    )


def _index_of_best(data: dict[str, Any]) -> int:
    """Index of the highest-accuracy model, ties broken by train order."""
    best_index = 0
    best_accuracy = data["models"][0]["accuracy"]
    for i, model in enumerate(data["models"][1:], start=1):
        if model["accuracy"] > best_accuracy:
            best_accuracy = model["accuracy"]
            best_index = i
    return best_index


def load_results(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
    path = Path(argv[1]) if len(argv) > 1 else DEFAULT_OUTPUT
    try:
        data = load_results(path)
        validate_results(data)
    except (jsonschema.ValidationError, ValidationError) as exc:
        print(f"VALIDATION FAILED: {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(f"VALIDATION FAILED: {path} does not exist", file=sys.stderr)
        return 1
    print(f"validation OK: {path} (best_model = {data['best_model']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
