import type { ModelResult } from "../types";

interface MetricCardsProps {
  model: ModelResult;
}

interface Card {
  testid: string;
  label: string;
  value: number;
}

function formatPercent(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}

export default function MetricCards({ model }: MetricCardsProps) {
  const cards: Card[] = [
    { testid: "metric-accuracy", label: "Accuracy", value: model.accuracy },
    {
      testid: "metric-precision",
      label: "Precision (macro)",
      value: model.precision_macro,
    },
    {
      testid: "metric-recall",
      label: "Recall (macro)",
      value: model.recall_macro,
    },
    { testid: "metric-f1", label: "F1 (macro)", value: model.f1_macro },
  ];

  return (
    <div
      className="metric-cards"
      role="list"
      aria-label="Selected model metrics"
    >
      {cards.map((card) => (
        <div
          key={card.testid}
          className="metric-card"
          role="listitem"
          data-testid={card.testid}
        >
          <span className="metric-card__label">{card.label}</span>
          <span className="metric-card__value">
            {formatPercent(card.value)}
          </span>
        </div>
      ))}
    </div>
  );
}
