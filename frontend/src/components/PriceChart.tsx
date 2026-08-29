import { useEffect, useRef, useState } from "react";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import type { Metrics } from "../api";

export function PriceChart({ metrics, symbol }: { metrics: Metrics | null; symbol: string }) {
  const [data, setData] = useState<{ t: number; mid: number | null }[]>([]);
  const lastTs = useRef<number>(0);

  // reset history when the active symbol changes so charts never mix feeds
  useEffect(() => {
    setData([]);
    lastTs.current = 0;
  }, [symbol]);

  useEffect(() => {
    if (metrics && metrics.symbol === symbol && metrics.mid !== null && metrics.ts !== lastTs.current) {
      lastTs.current = metrics.ts;
      setData((prev) => [...prev.slice(-119), { t: metrics.ts, mid: metrics.mid }]);
    }
  }, [metrics, symbol]);

  return (
    <div className="chart">
      <h3>Mid Price</h3>
      <ResponsiveContainer width="100%" height={200}>
        <LineChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#222" />
          <XAxis dataKey="t" hide />
          <YAxis domain={["auto", "auto"]} tick={{ fill: "#aaa", fontSize: 11 }} width={48} />
          <Tooltip contentStyle={{ background: "#111", border: "1px solid #333" }} labelFormatter={(t) => new Date(Number(t)).toLocaleTimeString()} />
          <Line type="monotone" dataKey="mid" stroke="#4fd1c5" dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
