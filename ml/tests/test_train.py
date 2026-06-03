"""Tests: schema/shape, quality floors, determinism, and no-fabrication.

The determinism and no-fabrication tests are the anti-cheating core: the first
proves the committed ``results.json`` is byte-reproducible, the second proves
its headline numbers are honestly derived from the stored predictions.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import jsonschema
import pytest

from ml import train, validate
from ml.schema import MODEL_NAMES, N_CLASSES, N_FEATURES, RESULTS_SCHEMA

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
COMMITTED_RESULTS = REPO_ROOT / "web" / "public" / "results.json"


@pytest.fixture(scope="module")
def results() -> dict:
    """The freshly computed results dictionary (real fit -> predict)."""
    return train.train()


@pytest.fixture(scope="module")
def committed() -> dict:
    return json.loads(COMMITTED_RESULTS.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# Schema & shape
# --------------------------------------------------------------------------- #
def test_generated_json_validates(results: dict) -> None:
    jsonschema.validate(instance=results, schema=RESULTS_SCHEMA)


def test_committed_json_validates(committed: dict) -> None:
    jsonschema.validate(instance=committed, schema=RESULTS_SCHEMA)


def test_three_models_in_canonical_order(results: dict) -> None:
    assert [m["name"] for m in results["models"]] == list(MODEL_NAMES)


def test_confusion_matrices_are_3x3(results: dict) -> None:
    for model in results["models"]:
        matrix = model["confusion_matrix"]
        assert len(matrix) == N_CLASSES
        assert all(len(row) == N_CLASSES for row in matrix)


def test_importance_arrays_match_feature_count(results: dict) -> None:
    n_features = len(results["dataset"]["feature_names"])
    assert n_features == N_FEATURES
    for model in results["models"]:
        assert len(model["feature_importances"]) == n_features


def test_per_class_aligns_with_class_names(results: dict) -> None:
    class_names = results["dataset"]["class_names"]
    for model in results["models"]:
        assert [pc["class_name"] for pc in model["per_class"]] == class_names


def test_predictions_length_equals_n_test(results: dict) -> None:
    assert len(results["predictions"]) == results["dataset"]["n_test"]


def test_split_sizes_are_consistent(results: dict) -> None:
    ds = results["dataset"]
    assert ds["n_train"] + ds["n_test"] == ds["n_samples"] == 150


# --------------------------------------------------------------------------- #
# Quality floors
# --------------------------------------------------------------------------- #
def test_best_accuracy_meets_floor(results: dict) -> None:
    best = max(m["accuracy"] for m in results["models"])
    assert best >= validate.BEST_ACCURACY_FLOOR


def test_every_model_meets_floor(results: dict) -> None:
    for model in results["models"]:
        assert model["accuracy"] >= validate.PER_MODEL_ACCURACY_FLOOR


def test_best_model_is_highest_accuracy(results: dict) -> None:
    best_name = results["best_model"]
    best_record = next(m for m in results["models"] if m["name"] == best_name)
    assert best_record["accuracy"] == max(m["accuracy"] for m in results["models"])


# --------------------------------------------------------------------------- #
# Determinism
# --------------------------------------------------------------------------- #
def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_regeneration_is_byte_identical(tmp_path: Path) -> None:
    out = tmp_path / "results.json"
    assert train.main(["train.py", str(out)]) == 0
    assert _sha256(out) == _sha256(COMMITTED_RESULTS), (
        "regenerated results.json differs from the committed file; "
        "the pipeline is not deterministic or the committed file is stale"
    )


def test_two_runs_produce_identical_dicts() -> None:
    assert train.train() == train.train()


# --------------------------------------------------------------------------- #
# No-fabrication: recompute headline numbers from stored predictions
# --------------------------------------------------------------------------- #
def test_accuracy_recomputed_from_predictions(committed: dict) -> None:
    preds = committed["predictions"]
    recomputed = sum(1 for p in preds if p["correct"]) / len(preds)
    best = next(m for m in committed["models"] if m["name"] == committed["best_model"])
    assert recomputed == pytest.approx(best["accuracy"], abs=1e-6)


def test_correct_flag_matches_labels(committed: dict) -> None:
    for p in committed["predictions"]:
        assert p["correct"] == (p["y_true"] == p["y_pred"])


def test_confusion_matrix_recomputed_from_predictions(committed: dict) -> None:
    class_names = committed["dataset"]["class_names"]
    index = {name: i for i, name in enumerate(class_names)}
    n = len(class_names)
    rebuilt = [[0] * n for _ in range(n)]
    for p in committed["predictions"]:
        rebuilt[index[p["y_true"]]][index[p["y_pred"]]] += 1
    best = next(m for m in committed["models"] if m["name"] == committed["best_model"])
    assert rebuilt == best["confusion_matrix"], (
        "stored confusion matrix does not match one rebuilt from predictions; "
        "metrics appear fabricated"
    )


def test_fabricated_metrics_are_detectable(committed: dict) -> None:
    """A tampered accuracy must fail the recomputation check."""
    tampered = copy.deepcopy(committed)
    best = next(m for m in tampered["models"] if m["name"] == tampered["best_model"])
    best["accuracy"] = 0.0  # obvious lie
    preds = tampered["predictions"]
    recomputed = sum(1 for p in preds if p["correct"]) / len(preds)
    assert recomputed != pytest.approx(best["accuracy"], abs=1e-6)


# --------------------------------------------------------------------------- #
# validate.py behaviour
# --------------------------------------------------------------------------- #
def test_validate_accepts_good_results(results: dict) -> None:
    validate.validate_results(results)  # must not raise


def test_validate_rejects_low_accuracy(results: dict) -> None:
    bad = copy.deepcopy(results)
    for model in bad["models"]:
        model["accuracy"] = 0.10
    with pytest.raises(validate.ValidationError):
        validate.validate_results(bad)


def test_validate_rejects_bad_best_model(results: dict) -> None:
    bad = copy.deepcopy(results)
    # Force best_model to disagree with the highest-accuracy model.
    bad["best_model"] = next(
        m["name"] for m in bad["models"] if m["name"] != results["best_model"]
    )
    with pytest.raises(validate.ValidationError):
        validate.validate_results(bad)


def test_validate_rejects_bad_row_sum(results: dict) -> None:
    bad = copy.deepcopy(results)
    bad["models"][0]["confusion_matrix"][0][0] += 5
    with pytest.raises(validate.ValidationError):
        validate.validate_results(bad)


def test_validate_rejects_wrong_predictions_length(results: dict) -> None:
    bad = copy.deepcopy(results)
    bad["predictions"] = bad["predictions"][:-1]
    with pytest.raises(validate.ValidationError):
        validate.validate_results(bad)


def test_validate_rejects_schema_violation(results: dict) -> None:
    bad = copy.deepcopy(results)
    del bad["models"][0]["accuracy"]
    with pytest.raises(jsonschema.ValidationError):
        validate.validate_results(bad)


def test_validate_main_passes_on_committed_file() -> None:
    assert validate.main(["validate.py", str(COMMITTED_RESULTS)]) == 0


def test_validate_main_fails_on_missing_file(tmp_path: Path) -> None:
    missing = tmp_path / "nope.json"
    assert validate.main(["validate.py", str(missing)]) == 1


def test_validate_main_fails_on_invalid_file(tmp_path: Path, results: dict) -> None:
    bad = copy.deepcopy(results)
    del bad["dataset"]
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    assert validate.main(["validate.py", str(path)]) == 1


def test_index_of_best_matches_best_model(results: dict) -> None:
    idx = validate._index_of_best(results)
    assert results["models"][idx]["name"] == results["best_model"]
