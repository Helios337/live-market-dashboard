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

// Optional shared-secret auth. Set VITE_API_KEY at build/dev time to talk to
// a backend with API_KEY configured. In the docker deployment the key is
// injected server-side by nginx, so the browser never needs it.
const API_KEY: string = import.meta.env.VITE_API_KEY ?? "";

function authHeaders(init?: RequestInit): RequestInit | undefined {
  if (!API_KEY) return init;
  return { ...init, headers: { ...init?.headers, "X-API-Key": API_KEY } };
}

export function connectStream(
  symbol: string,
  onMessage: (s: Snapshot) => void,
  onStatus: (connected: boolean) => void
) {
  const qs = API_KEY ? `?key=${encodeURIComponent(API_KEY)}` : "";
  const ws = new WebSocket(`${proto}://${location.host}/ws/stream/${symbol}${qs}`);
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
  const r = await fetch("/api/symbols", authHeaders());
  const j = await r.json();
  return j.symbols as string[];
}
