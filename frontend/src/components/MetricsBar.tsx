import React from "react";
import type { Metrics } from "../api";

function fmt(n: number | null, d = 2): string {
  return n === null || n === undefined ? "—" : n.toFixed(d);
}

export function MetricsBar({ m }: { m: Metrics | null }) {
  if (!m) return <div className="metrics">Waiting for data…</div>;
  const pnl = (m.realized_pnl ?? 0) + (m.unrealized_pnl ?? 0);
  return (
    <div className="metrics">
      <div className="metric"><label>Mid</label><span>{fmt(m.mid)}</span></div>
      <div className="metric"><label>Spread</label><span>{fmt(m.spread)}</span></div>
      <div className="metric"><label>Latency avg</label><span>{fmt(m.latency_ms_avg, 3)} ms</span></div>
      <div className="metric"><label>Latency p95</label><span>{fmt(m.latency_ms_p95, 3)} ms</span></div>
      <div className="metric"><label>Volume (10s)</label><span>{fmt(m.volume_window, 2)}</span></div>
      <div className="metric"><label>Position</label><span>{fmt(m.position, 4)}</span></div>
      <div className="metric"><label>Avg entry</label><span>{fmt(m.avg_entry)}</span></div>
      <div className="metric"><label>Realized PnL</label><span className={m.realized_pnl >= 0 ? "pos" : "neg"}>{fmt(m.realized_pnl)}</span></div>
      <div className="metric"><label>Unrealized PnL</label><span className={m.unrealized_pnl >= 0 ? "pos" : "neg"}>{fmt(m.unrealized_pnl)}</span></div>
      <div className="metric"><label>Total PnL</label><span className={pnl >= 0 ? "pos" : "neg"}>{fmt(pnl)}</span></div>
    </div>
  );
}
