export interface BookLevel {
  price: number;
  size: number;
}

export interface OrderBook {
  symbol: string;
  ts: number;
  bids: BookLevel[];
  asks: BookLevel[];
}

export interface Metrics {
  symbol: string;
  ts: number;
  mid: number | null;
  spread: number | null;
  best_bid: number | null;
  best_ask: number | null;
  latency_ms_avg: number | null;
  latency_ms_p95: number | null;
  volume_window: number;
  position: number;
  avg_entry: number | null;
  realized_pnl: number;
  unrealized_pnl: number;
}

export interface Snapshot {
  book: OrderBook;
  metrics: Metrics;
}

const proto = location.protocol === "https:" ? "wss" : "ws";

export function connectStream(
  symbol: string,
  onMessage: (s: Snapshot) => void,
  onStatus: (connected: boolean) => void
) {
  const ws = new WebSocket(`${proto}://${location.host}/ws/stream/${symbol}`);
  ws.onopen = () => onStatus(true);
  ws.onclose = () => onStatus(false);
  ws.onmessage = (ev) => {
    try {
      const data = JSON.parse(ev.data);
      if (data.book && data.metrics) onMessage(data as Snapshot);
    } catch {
      /* ignore malformed */
    }
  };
  return ws;
}

export async function fetchSymbols(): Promise<string[]> {
  const r = await fetch("/api/symbols");
  const j = await r.json();
  return j.symbols as string[];
}
