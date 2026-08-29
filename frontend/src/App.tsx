import { useEffect, useState } from "react";
import { connectStream, fetchSymbols, type Snapshot, type OrderBook, type Metrics } from "./api";
import { OrderBook as OrderBookPanel } from "./components/OrderBook";
import { MetricsBar } from "./components/MetricsBar";
import { PriceChart } from "./components/PriceChart";
import { VolumeChart } from "./components/VolumeChart";

export function App() {
  const [symbols, setSymbols] = useState<string[]>([]);
  const [active, setActive] = useState<string>("BTCUSDT");
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    fetchSymbols().then((s) => {
      if (s.length) setSymbols(s);
    }).catch(() => {});
  }, []);

  useEffect(() => {
    setSnapshot(null);
    let ws: WebSocket | null = null;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let closed = false;

    const handleStatus = (ok: boolean) => {
      if (closed) return;
      setConnected(ok);
      if (!ok) timer = setTimeout(connect, 1500);
    };

    const connect = () => {
      ws = connectStream(active, (s) => !closed && setSnapshot(s), handleStatus);
    };

    connect();

    return () => {
      closed = true;
      // unlink callbacks before closing so no reconnect is scheduled
      if (ws) {
        ws.onclose = null;
        ws.close();
      }
      if (timer) clearTimeout(timer);
    };
  }, [active]);

  const book: OrderBook | null = snapshot?.book ?? null;
  const metrics: Metrics | null = snapshot?.metrics ?? null;

  return (
    <div className="app">
      <header>
        <h1>Live Market Dashboard</h1>
        <span className={connected ? "dot on" : "dot off"}>
          {connected ? "LIVE" : "reconnecting..."}
        </span>
      </header>
      <div className="symbols">
        {(symbols.length ? symbols : [active]).map((s) => (
          <button key={s} className={s === active ? "sym active" : "sym"} onClick={() => setActive(s)}>
            {s}
          </button>
        ))}
      </div>
      <MetricsBar m={metrics} />
      <div className="grid">
        <OrderBookPanel book={book} />
        <div className="charts">
          <PriceChart metrics={metrics} symbol={active} />
          <VolumeChart metrics={metrics} symbol={active} />
        </div>
      </div>
    </div>
  );
}

