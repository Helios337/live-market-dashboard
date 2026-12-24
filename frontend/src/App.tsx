import { useMarket, type Status } from "./useMarket";
import { priceDecimals } from "./format";
import { OrderBook } from "./components/OrderBook";
import { MetricsBar } from "./components/MetricsBar";
import { OrderTicket } from "./components/OrderTicket";
import { PriceChart } from "./components/PriceChart";
import { VolumeChart } from "./components/VolumeChart";
import { axisWidth } from "./components/chart";

const STATUS: Record<Status, { label: string; className: string }> = {
  live: { label: "LIVE", className: "dot on" },
  silent: { label: "No new prices", className: "dot warn" },
  offline: { label: "Reconnecting...", className: "dot off" },
};

export function App() {
  const { symbols, active, choose, status, problem, snapshot, chart } = useMarket();
  const decimals = priceDecimals(snapshot?.book ?? null);
  // The same for both charts, so that their time axes line up.
  const axis = axisWidth(snapshot?.metrics.mid ?? 0, decimals);

  return (
    <div className="app">
      <header>
        <h1>Live Market Dashboard</h1>
        <span role="status" className={STATUS[status].className}>{STATUS[status].label}</span>
      </header>
      <div className="symbols">
        {symbols.map((s) => (
          <button key={s} className={s === active ? "sym active" : "sym"} aria-pressed={s === active} onClick={() => choose(s)}>
            {s}
          </button>
        ))}
      </div>
      <MetricsBar m={snapshot?.metrics ?? null} decimals={decimals} problem={problem} />
      <div className="grid">
        <div className="column">
          <OrderBook book={snapshot?.book ?? null} decimals={decimals} />
          {active && (
            <OrderTicket key={active} symbol={active} position={snapshot?.metrics.position ?? 0} decimals={decimals} live={status === "live"} />
          )}
        </div>
        <div className="column">
          <PriceChart data={chart} decimals={decimals} width={axis} />
          <VolumeChart data={chart} width={axis} />
        </div>
      </div>
    </div>
  );
}
