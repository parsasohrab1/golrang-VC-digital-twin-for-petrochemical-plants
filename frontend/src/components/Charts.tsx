import { CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Scatter, Tooltip, XAxis, YAxis } from "recharts";

type LineSpec = { key: string; name: string; color: string; dash?: string };
type ScatterSpec = { data: Record<string, number | string>[]; name: string; color: string; y: string };

export function Trend({
  data,
  lines,
  scatters = [],
  height = 280,
}: {
  data: Record<string, number | string | null | undefined>[];
  lines: LineSpec[];
  scatters?: ScatterSpec[];
  height?: number;
}) {
  return (
    <div className="chart" dir="ltr">
      <ResponsiveContainer width="100%" height={height}>
        <ComposedChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
          <CartesianGrid stroke="rgba(148,184,196,0.14)" vertical={false} />
          <XAxis
            dataKey="t"
            type="number"
            tickFormatter={(value) => `${Math.round(Number(value) / 60)}h`}
            stroke="#8ea4ae"
            tick={{ fill: "#8ea4ae", fontSize: 11 }}
          />
          <YAxis
            stroke="#8ea4ae"
            tick={{ fill: "#8ea4ae", fontSize: 11 }}
            width={48}
            domain={[(min: number) => min - Math.abs(min) * 0.12, (max: number) => max + Math.abs(max) * 0.12]}
          />
          <Tooltip
            contentStyle={{ background: "#0c1e27", border: "1px solid rgba(126,196,186,0.35)", borderRadius: 10 }}
            labelFormatter={(_label, payload) => String(payload?.[0]?.payload?.ts ?? "")}
          />
          <Legend />
          {lines.map((line) => (
            <Line
              key={line.key}
              type="monotone"
              dataKey={line.key}
              name={line.name}
              stroke={line.color}
              strokeDasharray={line.dash}
              dot={false}
              strokeWidth={2}
              connectNulls
            />
          ))}
          {scatters.map((series) => (
            <Scatter key={series.name} data={series.data} dataKey={series.y} name={series.name} fill={series.color} />
          ))}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
