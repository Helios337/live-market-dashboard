import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import type { ChartPoint } from "../api";
import { fmt } from "../format";
import { GRID, MARGIN, TIME_AXIS, TOOLTIP, VALUE_AXIS } from "./chart";

export function PriceChart({ data, decimals, width }: { data: ChartPoint[]; decimals: number; width: number }) {
  return (
    <section className="panel">
      <h2>Mid price</h2>
      <ResponsiveContainer width="100%" height={220}>
        <LineChart data={data} margin={MARGIN}>
          <CartesianGrid {...GRID} />
          <XAxis {...TIME_AXIS} />
          <YAxis {...VALUE_AXIS} domain={["auto", "auto"]} width={width} tickFormatter={(v: number) => fmt(v, decimals)} />
          <Tooltip {...TOOLTIP} formatter={(v: number) => [fmt(v, decimals), "Mid price"]} />
          <Line dataKey="mid" stroke="#4fd1c5" strokeWidth={2} dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </section>
  );
}
