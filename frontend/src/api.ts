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

export interface ChartPoint {
  ts: number;
  mid: number | null;
  volume: number;
}

export interface Snapshot {
  book: OrderBook;
  metrics: Metrics;
  /** Only in the first frame: one point per second from before the page was opened. */
  chart?: ChartPoint[];
}

export type Side = "buy" | "sell";

export interface Order {
  symbol: string;
  side: Side;
  qty: number;
  price: number;
  ts: number;
}

const proto = location.protocol === "https:" ? "wss" : "ws";

// Optional shared-secret auth. Set VITE_API_KEY at build/dev time to talk to
// a backend with API_KEY configured. In the docker deployment the key is
// injected server-side by nginx, so the browser never needs it.
const API_KEY: string = import.meta.env.VITE_API_KEY ?? "";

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

async function request<T>(path: string, body?: object): Promise<T> {
  const headers: Record<string, string> = {};
  if (API_KEY) headers["X-API-Key"] = API_KEY;
  if (body) headers["Content-Type"] = "application/json";
  const r = await fetch(`/api${path}`, { method: body ? "POST" : "GET", headers, body: body && JSON.stringify(body) }).catch(() => {
    throw new Error("The server does not answer.");
  });
  if (r.ok) return r.json();
  const { detail } = await r.json().catch(() => ({ detail: null }));
  throw new Error(typeof detail === "string" ? detail : `The server answered with an error (${r.status}).`);
}

export const fetchSymbols = async () => (await request<{ symbols: string[] }>("/symbols")).symbols;
export const fetchOrders = (symbol: string) => request<Order[]>(`/orders/${symbol}?limit=5`);
export const placeOrder = (order: { symbol: string; side: Side; qty: number }) => request<Order>("/orders", order);
