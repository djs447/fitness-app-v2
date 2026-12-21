import { useId } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  formatDuration,
  formatMetric,
  type MetricDisplay,
  type MetricKind,
} from "@/shared/lib/units";

import { type MetricSeries, useMetricSeries } from "../hooks/use-metric-series";

/**
 * Charts of pace or speed, heart rate and cadence across the Workout, each
 * omitted when not recorded (FR-MET-004). Each chart has a text summary, so
 * nothing rests on the picture alone. Loaded lazily with Recharts.
 */
export function MetricCharts({ workoutId, display }: MetricChartsProps) {
  const series = useMetricSeries(workoutId);
  if (series.isError) return <p role="alert">Could not load the charts.</p>;
  if (series.isPending) return <p role="status">Loading the charts…</p>;
  if (!series.data) return null;

  const charts = chartsFor(series.data, display);
  if (charts.length === 0) return null;
  return (
    <section className="flex flex-col gap-6">
      {charts.map((chart) => (
        <MetricChart
          key={chart.title}
          chart={chart}
          elapsed={series.data?.elapsed ?? []}
          display={display}
        />
      ))}
    </section>
  );
}

function MetricChart({ chart, elapsed, display }: MetricChartProps) {
  const titleId = useId();
  const format = (value: number) => formatMetric(chart.kind, value, display);
  const data = elapsed.map((seconds, index) => ({
    seconds,
    value: chart.values[index] ?? null,
  }));
  const recorded = chart.values.filter(
    (value): value is number => value !== null,
  );
  // Every sample spans the same time, so the plain mean is the time-weighted one.
  const average =
    recorded.reduce((sum, value) => sum + value, 0) / recorded.length;
  const summary = `Average ${format(average)}, ${chart.highWord} ${format(
    Math.max(...recorded),
  )}, ${chart.lowWord} ${format(Math.min(...recorded))}`;

  return (
    <figure aria-labelledby={titleId} className="flex flex-col gap-2">
      <h3 id={titleId} className="font-semibold">
        {chart.title}
      </h3>
      <p className="text-sm text-muted-foreground">{summary}</p>
      <div aria-hidden="true" className="h-48 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart
            data={data}
            margin={{ top: 8, right: 8, bottom: 0, left: 0 }}
          >
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis
              dataKey="seconds"
              type="number"
              domain={["dataMin", "dataMax"]}
              tickFormatter={formatDuration}
            />
            <YAxis
              width={72}
              tickFormatter={format}
              domain={["auto", "auto"]}
            />
            <Tooltip
              labelFormatter={(seconds) => formatDuration(Number(seconds))}
              formatter={(value) => [format(Number(value)), chart.title]}
            />
            <Line
              type="monotone"
              dataKey="value"
              stroke="var(--color-primary)"
              dot={false}
              connectNulls
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}

/** The charts a Workout's series make, in display order, by what each measures. */
function chartsFor(series: MetricSeries, display: MetricDisplay): Chart[] {
  const charts: Chart[] = [];
  if (series.speed)
    charts.push({
      title: display.speedDisplay === "pace" ? "Pace" : "Speed",
      kind: "speed",
      values: series.speed,
      highWord: "best",
      lowWord: "slowest",
    });
  if (series.heart_rate)
    charts.push({
      title: "Heart rate",
      kind: "heart_rate",
      values: series.heart_rate,
      highWord: "highest",
      lowWord: "lowest",
    });
  if (series.cadence)
    charts.push({
      title: "Cadence",
      kind: "cadence",
      values: series.cadence,
      highWord: "highest",
      lowWord: "lowest",
    });
  return charts.filter((chart) => chart.values.some((value) => value !== null));
}

interface Chart {
  title: string;
  kind: MetricKind;
  values: (number | null)[];
  /** The words for the highest and lowest values, e.g. "best" and "slowest". */
  highWord: string;
  lowWord: string;
}

interface MetricChartsProps {
  workoutId: number;
  display: MetricDisplay;
}

interface MetricChartProps {
  chart: Chart;
  elapsed: number[];
  display: MetricDisplay;
}
