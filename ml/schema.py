"""JSON Schema for ``results.json`` -- the SINGLE SOURCE OF TRUTH.

Both :mod:`ml.validate` and the frontend ``web/src/types.ts`` are derived
from this schema. Keep all three in lock-step.
"""

from __future__ import annotations

from typing import Any

# Number of features and classes in the Iris dataset are fixed.
N_FEATURES = 4
N_CLASSES = 3

# Canonical, ordered list of model identifiers (train order is significant:
# it is the deterministic tie-break for ``best_model``).
MODEL_NAMES = ("logistic_regression", "decision_tree", "random_forest")

_FLOAT_0_1: dict[str, Any] = {"type": "number", "minimum": 0.0, "maximum": 1.0}

_PER_CLASS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["class_name", "precision", "recall", "f1", "support"],
    "properties": {
        "class_name": {"type": "string", "minLength": 1},
        "precision": _FLOAT_0_1,
        "recall": _FLOAT_0_1,
        "f1": _FLOAT_0_1,
        "support": {"type": "integer", "minimum": 0},
    },
}

_CONFUSION_ROW_SCHEMA: dict[str, Any] = {
    "type": "array",
    "minItems": N_CLASSES,
    "maxItems": N_CLASSES,
    "items": {"type": "integer", "minimum": 0},
}

_MODEL_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "name",
        "display_name",
        "accuracy",
        "precision_macro",
        "recall_macro",
        "f1_macro",
        "confusion_matrix",
        "per_class",
        "feature_importances",
    ],
    "properties": {
        "name": {"type": "string", "enum": list(MODEL_NAMES)},
        "display_name": {"type": "string", "minLength": 1},
        "accuracy": _FLOAT_0_1,
        "precision_macro": _FLOAT_0_1,
        "recall_macro": _FLOAT_0_1,
        "f1_macro": _FLOAT_0_1,
        "confusion_matrix": {
            "type": "array",
            "minItems": N_CLASSES,
            "maxItems": N_CLASSES,
            "items": _CONFUSION_ROW_SCHEMA,
        },
        "per_class": {
            "type": "array",
            "minItems": N_CLASSES,
            "maxItems": N_CLASSES,
            "items": _PER_CLASS_SCHEMA,
        },
        "feature_importances": {
            "type": "array",
            "minItems": N_FEATURES,
            "maxItems": N_FEATURES,
            "items": {"type": "number"},
        },
    },
}

_PREDICTION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["index", "y_true", "y_pred", "correct"],
    "properties": {
        "index": {"type": "integer", "minimum": 0},
        "y_true": {"type": "string", "minLength": 1},
        "y_pred": {"type": "string", "minLength": 1},
        "correct": {"type": "boolean"},
    },
}

_DATASET_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "name",
        "n_samples",
        "n_train",
        "n_test",
        "feature_names",
        "class_names",
    ],
    "properties": {
        "name": {"type": "string", "minLength": 1},
        "n_samples": {"type": "integer", "minimum": 1},
        "n_train": {"type": "integer", "minimum": 1},
        "n_test": {"type": "integer", "minimum": 1},
        "feature_names": {
            "type": "array",
            "minItems": N_FEATURES,
            "maxItems": N_FEATURES,
            "items": {"type": "string", "minLength": 1},
        },
        "class_names": {
            "type": "array",
            "minItems": N_CLASSES,
            "maxItems": N_CLASSES,
            "items": {"type": "string", "minLength": 1},
        },
    },
}

RESULTS_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "IrisClassificationResults",
    "type": "object",
    "additionalProperties": False,
    "required": ["dataset", "models", "best_model", "predictions"],
    "properties": {
        "dataset": _DATASET_SCHEMA,
        "models": {
            "type": "array",
            "minItems": len(MODEL_NAMES),
            "maxItems": len(MODEL_NAMES),
            "items": _MODEL_SCHEMA,
        },
        "best_model": {"type": "string", "enum": list(MODEL_NAMES)},
        "predictions": {
            "type": "array",
            "minItems": 1,
            "items": _PREDICTION_SCHEMA,
        },
    },
}
