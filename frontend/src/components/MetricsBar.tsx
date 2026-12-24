import type { Metrics } from "../api";
import { amount, fmt } from "../format";

const tone = (n: number) => (n > 0 ? "pos" : n < 0 ? "neg" : "");

export function MetricsBar({ m, decimals, problem }: { m: Metrics | null; decimals: number; problem: string | null }) {
  if (!m) return <div className="metrics">{problem ?? "Waiting for data…"}</div>;
  const total = m.realized_pnl + m.unrealized_pnl;
  return (
    <div className="metrics">
      <div className="metric"><label>Mid</label><span>{fmt(m.mid, decimals)}</span></div>
      <div className="metric"><label>Spread</label><span>{fmt(m.spread, decimals)}</span></div>
      <div className="metric"><label>Latency avg</label><span>{fmt(m.latency_ms_avg, 1)} ms</span></div>
      <div className="metric"><label>Latency p95</label><span>{fmt(m.latency_ms_p95, 1)} ms</span></div>
      <div className="metric"><label>Volume (10s)</label><span>{fmt(m.volume_window)}</span></div>
      <div className="metric"><label>Position</label><span>{amount(m.position)}</span></div>
      <div className="metric"><label>Avg entry</label><span>{fmt(m.avg_entry, decimals)}</span></div>
      <div className="metric"><label>Realized PnL</label><span className={tone(m.realized_pnl)}>{fmt(m.realized_pnl)}</span></div>
      <div className="metric"><label>Unrealized PnL</label><span className={tone(m.unrealized_pnl)}>{fmt(m.unrealized_pnl)}</span></div>
      <div className="metric"><label>Total PnL</label><span className={tone(total)}>{fmt(total)}</span></div>
    </div>
  );
}
