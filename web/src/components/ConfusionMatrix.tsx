import type { ModelResult } from "../types";

interface ConfusionMatrixProps {
  model: ModelResult;
  classNames: string[];
}

// Map a 0..1 intensity to a blue background light enough to keep dark text
// at a >= 4.5:1 contrast ratio (lightness never drops below 62%).
function cellBackground(intensity: number): string {
  const lightness = 96 - intensity * 34;
  return `hsl(213, 70%, ${lightness}%)`;
}

export default function ConfusionMatrix({
  model,
  classNames,
}: ConfusionMatrixProps) {
  const matrix = model.confusion_matrix;
  const maxValue = Math.max(1, ...matrix.flat());

  return (
    <section className="card" aria-labelledby="confusion-matrix-heading">
      <h2 id="confusion-matrix-heading">
        Confusion matrix — {model.display_name}
      </h2>
      <p className="card__hint">
        Rows: actual class &middot; Columns: predicted class
      </p>
      <div
        className="confusion-matrix"
        data-testid="confusion-matrix"
        role="table"
        aria-label={`Confusion matrix for ${model.display_name}`}
      >
        <div
          className="confusion-matrix__row confusion-matrix__row--header"
          role="row"
        >
          <div className="confusion-matrix__corner" role="columnheader">
            <span className="visually-hidden">Actual \ Predicted</span>
          </div>
          {classNames.map((name) => (
            <div
              key={name}
              className="confusion-matrix__head"
              role="columnheader"
            >
              {name}
            </div>
          ))}
        </div>
        {matrix.map((row, rowIndex) => (
          <div
            className="confusion-matrix__row"
            role="row"
            key={classNames[rowIndex]}
          >
            <div className="confusion-matrix__head" role="rowheader">
              {classNames[rowIndex]}
            </div>
            {row.map((value, colIndex) => (
              <div
                key={`${classNames[rowIndex]}-${classNames[colIndex]}`}
                className="confusion-matrix__cell"
                data-testid="cm-cell"
                role="cell"
                style={{ backgroundColor: cellBackground(value / maxValue) }}
                aria-label={`Actual ${classNames[rowIndex]}, predicted ${classNames[colIndex]}: ${value}`}
              >
                {value}
              </div>
            ))}
          </div>
        ))}
      </div>
    </section>
  );
}
