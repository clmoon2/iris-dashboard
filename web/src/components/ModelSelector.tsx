import type { ModelResult, ModelName } from "../types";

interface ModelSelectorProps {
  models: ModelResult[];
  selected: ModelName;
  bestModel: ModelName;
  onChange: (name: ModelName) => void;
}

export default function ModelSelector({
  models,
  selected,
  bestModel,
  onChange,
}: ModelSelectorProps) {
  return (
    <div className="model-selector">
      <label htmlFor="model-select" className="model-selector__label">
        Model
      </label>
      <select
        id="model-select"
        data-testid="model-selector"
        value={selected}
        onChange={(event) => onChange(event.target.value as ModelName)}
      >
        {models.map((model) => (
          <option key={model.name} value={model.name}>
            {model.display_name}
            {model.name === bestModel ? " (best)" : ""}
          </option>
        ))}
      </select>
    </div>
  );
}
