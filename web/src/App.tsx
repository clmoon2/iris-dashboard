import { useEffect, useMemo, useState } from "react";
import type { ModelName, Results } from "./types";
import MetricCards from "./components/MetricCards";
import ModelSelector from "./components/ModelSelector";
import AccuracyChart from "./components/AccuracyChart";
import ConfusionMatrix from "./components/ConfusionMatrix";
import FeatureImportance from "./components/FeatureImportance";

type LoadState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; data: Results };

export default function App() {
  const [state, setState] = useState<LoadState>({ status: "loading" });
  const [selected, setSelected] = useState<ModelName | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch("/results.json")
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Failed to load results.json (${response.status})`);
        }
        return response.json() as Promise<Results>;
      })
      .then((data) => {
        if (!cancelled) {
          setState({ status: "ready", data });
          setSelected(data.best_model);
        }
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          const message =
            error instanceof Error ? error.message : "Unknown error";
          setState({ status: "error", message });
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const selectedModel = useMemo(() => {
    if (state.status !== "ready" || selected === null) {
      return null;
    }
    return state.data.models.find((model) => model.name === selected) ?? null;
  }, [state, selected]);

  if (state.status === "loading") {
    return (
      <main className="app">
        <p data-testid="loading" className="status-message">
          Loading results…
        </p>
      </main>
    );
  }

  if (state.status === "error") {
    return (
      <main className="app">
        <p data-testid="error" className="status-message status-message--error">
          Could not load dashboard data: {state.message}
        </p>
      </main>
    );
  }

  const { data } = state;
  if (!selectedModel || selected === null) {
    return (
      <main className="app">
        <p className="status-message">No model data available.</p>
      </main>
    );
  }

  return (
    <main className="app">
      <header className="app__header">
        <h1>Iris Classification Dashboard</h1>
        <p className="app__subtitle">
          Three scikit-learn classifiers on the {data.dataset.name} dataset
          &middot; {data.dataset.n_train} train / {data.dataset.n_test} test
          samples &middot; best model:{" "}
          <strong>
            {data.models.find((m) => m.name === data.best_model)?.display_name}
          </strong>
        </p>
        <ModelSelector
          models={data.models}
          selected={selected}
          bestModel={data.best_model}
          onChange={setSelected}
        />
      </header>

      <MetricCards model={selectedModel} />

      <div className="grid">
        <AccuracyChart models={data.models} selected={selected} />
        <ConfusionMatrix
          model={selectedModel}
          classNames={data.dataset.class_names}
        />
        <FeatureImportance
          model={selectedModel}
          featureNames={data.dataset.feature_names}
        />
      </div>

      <footer className="app__footer">
        Metrics computed on a held-out stratified test set (seed 42). Numbers
        are regenerated deterministically by <code>ml/train.py</code>.
      </footer>
    </main>
  );
}
