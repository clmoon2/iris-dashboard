import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ModelResult } from "../types";

interface FeatureImportanceProps {
  model: ModelResult;
  featureNames: string[];
}

// Trim sklearn's "(cm)" suffix for compact axis labels.
function shortLabel(name: string): string {
  return name.replace(/\s*\(cm\)\s*$/, "");
}

export default function FeatureImportance({
  model,
  featureNames,
}: FeatureImportanceProps) {
  const data = featureNames.map((name, i) => ({
    feature: shortLabel(name),
    importance: Number(model.feature_importances[i].toFixed(4)),
  }));

  return (
    <section className="card" aria-labelledby="feature-importance-heading">
      <h2 id="feature-importance-heading">
        Permutation feature importance — {model.display_name}
      </h2>
      <div className="chart-wrapper" data-testid="feature-importance-chart">
        <ResponsiveContainer width="100%" height={280}>
          <BarChart
            data={data}
            margin={{ top: 8, right: 16, bottom: 8, left: 0 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="feature" tick={{ fontSize: 12 }} />
            <YAxis tick={{ fontSize: 12 }} />
            <Tooltip formatter={(value: number) => value.toFixed(4)} />
            <Bar
              dataKey="importance"
              fill="#0d9488"
              isAnimationActive={false}
              radius={[4, 4, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
