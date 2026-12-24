import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import type { ChartPoint } from "../api";
import { fmt } from "../format";
import { GRID, MARGIN, TIME_AXIS, TOOLTIP, VALUE_AXIS } from "./chart";

export function VolumeChart({ data, width }: { data: ChartPoint[]; width: number }) {
  return (
    <section className="panel">
      <h2>Volume in the last 10 seconds</h2>
      <ResponsiveContainer width="100%" height={180}>
        <AreaChart data={data} margin={MARGIN}>
          <CartesianGrid {...GRID} />
          <XAxis {...TIME_AXIS} />
          <YAxis {...VALUE_AXIS} width={width} />
          <Tooltip {...TOOLTIP} formatter={(v: number) => [fmt(v), "Volume"]} />
          <Area dataKey="volume" stroke="#f6ad55" strokeWidth={2} fill="#f6ad55" fillOpacity={0.2} isAnimationActive={false} />
        </AreaChart>
      </ResponsiveContainer>
    </section>
  );
}
