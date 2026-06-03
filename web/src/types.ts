/**
 * TypeScript types mirroring `ml/schema.py` (the single source of truth).
 * Any change to the JSON Schema must be reflected here.
 */

export type ModelName =
  | "logistic_regression"
  | "decision_tree"
  | "random_forest";

export interface Dataset {
  name: string;
  n_samples: number;
  n_train: number;
  n_test: number;
  feature_names: string[];
  class_names: string[];
}

export interface PerClassMetrics {
  class_name: string;
  precision: number;
  recall: number;
  f1: number;
  support: number;
}

export interface ModelResult {
  name: ModelName;
  display_name: string;
  accuracy: number;
  precision_macro: number;
  recall_macro: number;
  f1_macro: number;
  confusion_matrix: number[][];
  per_class: PerClassMetrics[];
  feature_importances: number[];
}

export interface Prediction {
  index: number;
  y_true: string;
  y_pred: string;
  correct: boolean;
}

export interface Results {
  dataset: Dataset;
  models: ModelResult[];
  best_model: ModelName;
  predictions: Prediction[];
}
