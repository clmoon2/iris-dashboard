import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ModelResult, ModelName } from "../types";

interface AccuracyChartProps {
  models: ModelResult[];
  selected: ModelName;
}

export default function AccuracyChart({
  models,
  selected,
}: AccuracyChartProps) {
  const data = models.map((model) => ({
    name: model.display_name,
    id: model.name,
    accuracy: Number((model.accuracy * 100).toFixed(1)),
  }));

  return (
    <section className="card" aria-labelledby="accuracy-chart-heading">
      <h2 id="accuracy-chart-heading">Model accuracy comparison</h2>
      <div className="chart-wrapper" data-testid="accuracy-chart">
        <ResponsiveContainer width="100%" height={280}>
          <BarChart
            data={data}
            margin={{ top: 8, right: 16, bottom: 8, left: 0 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="name" tick={{ fontSize: 12 }} />
            <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 12 }} />
            <Tooltip formatter={(value: number) => `${value}%`} />
            <Bar
              dataKey="accuracy"
              isAnimationActive={false}
              radius={[4, 4, 0, 0]}
            >
              {data.map((entry) => (
                <Cell
                  key={entry.id}
                  fill={entry.id === selected ? "#2563eb" : "#94a3b8"}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
