import React, { useEffect, useState } from "react";
import { connectStream, fetchSymbols, type Snapshot, type OrderBook, type Metrics } from "./api";
import { OrderBook as OrderBookPanel } from "./components/OrderBook";
import { MetricsBar } from "./components/MetricsBar";
import { PriceChart } from "./components/PriceChart";
import { VolumeChart, SymbolPicker } from "./components/VolumeChart";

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
    let ws: WebSocket | null = null;
    let closed = false;
    const connect = () => {
      ws = connectStream(
        active,
        (s) => setSnapshot(s),
        (c) => setConnected(c)
      );
      ws.onclose = () => {
        if (!closed) setTimeout(connect, 1500);
      };
    };
    connect();
    return () => {
      closed = true;
      ws?.close();
    };
  }, [active]);

  const book: OrderBook | null = snapshot?.book ?? null;
  const metrics: Metrics | null = snapshot?.metrics ?? null;

  return (
    <div className="app">
      <header>
        <h1>Live Market Dashboard</h1>
        <span className={connected ? "dot on" : "dot off"}>
          {connected ? "LIVE" : "reconnecting…"}
        </span>
      </header>
      <SymbolPicker symbols={symbols.length ? symbols : [active]} active={active} onSelect={setActive} />
      <MetricsBar m={metrics} />
      <div className="grid">
        <OrderBookPanel book={book} />
        <div className="charts">
          <PriceChart metrics={metrics} />
          <VolumeChart metrics={metrics} />
        </div>
      </div>
    </div>
  );
}
