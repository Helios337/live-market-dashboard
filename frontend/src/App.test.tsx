import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { App } from "./App";
import type { Snapshot } from "./api";
import { SILENT_MS } from "./useMarket";

let sockets: FakeSocket[];
class FakeSocket {
  onopen = () => {};
  onclose = () => {};
  onmessage = (_: { data: string }) => {};
  close = vi.fn();
  constructor(public url: string) {
    sockets.push(this);
  }
}

let tracked: string[] | null; // null: the server is down
let answer: { status: number; body: object };
const posted: object[] = [];

beforeEach(() => {
  vi.useFakeTimers();
  sockets = [];
  tracked = ["BTCUSDT", "ETHUSDT"];
  posted.length = 0;
  vi.stubGlobal("WebSocket", FakeSocket);
  vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} });
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    if (!tracked) throw new TypeError("Failed to fetch");
    if (init?.method === "POST") {
      posted.push(JSON.parse(init.body as string));
      return new Response(JSON.stringify(answer.body), { status: answer.status });
    }
    return new Response(JSON.stringify(url === "/api/symbols" ? { symbols: tracked } : []));
  });
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));
const status = () => within(screen.getByRole("banner")).getByRole("status").textContent;
const metric = (name: string) => screen.getByText(name).nextSibling!.textContent;

function snapshot(price: number, position = 0): Snapshot {
  const step = price * 0.001;
  return {
    book: { symbol: "", ts: 1000, bids: [{ price, size: 1 }], asks: [{ price: Number((price + step).toFixed(8)), size: 2 }] },
    metrics: {
      symbol: "", ts: 1000, mid: price, spread: step, best_bid: price, best_ask: price + step, latency_ms_avg: 1.5, latency_ms_p95: 3,
      volume_window: 5, position, avg_entry: position ? price : null, realized_pnl: 0, unrealized_pnl: -0,
    },
  };
}

async function open(first = snapshot(100)) {
  render(<App />);
  await pass(0);
  const ws = sockets[sockets.length - 1];
  act(() => ws.onopen());
  act(() => ws.onmessage({ data: JSON.stringify(first) }));
  return ws;
}

it("shows a symbol the server tracks, whatever that is", async () => {
  tracked = ["SOLUSDT"];
  await open();
  expect(sockets.map((s) => s.url)).toEqual([expect.stringMatching(/\/ws\/stream\/SOLUSDT$/)]);
  expect(status()).toBe("LIVE");
});

it("waits for a server that starts after the page", async () => {
  tracked = null;
  render(<App />);
  await pass(4000);
  expect(screen.getByText("The server does not answer.")).toBeTruthy();
  tracked = ["BTCUSDT", "ETHUSDT"];
  await pass(1500);
  expect(screen.getByRole("button", { name: "ETHUSDT" })).toBeTruthy();
  expect(sockets).toHaveLength(1);
});

it("does not call old prices live", async () => {
  const ws = await open();
  await pass(SILENT_MS - 1);
  expect(status()).toBe("LIVE");
  await pass(1);
  expect(status()).toBe("No new prices");
  expect(screen.getByRole<HTMLButtonElement>("button", { name: "Buy" }).disabled).toBe(true);
  act(() => ws.onmessage({ data: JSON.stringify(snapshot(101)) }));
  expect(status()).toBe("LIVE");
  act(() => ws.onclose());
  expect(status()).toBe("Reconnecting...");
  await pass(1500);
  expect(sockets).toHaveLength(2);
});

it("shows every digit of a cheap coin", async () => {
  await open(snapshot(0.00001234));
  expect(metric("Mid")).toBe("0.00001234");
});

it("never writes minus zero", async () => {
  await open();
  expect(metric("Unrealized PnL")).toBe("0.00");
});

it("buys at the market price and reports the fill", async () => {
  answer = { status: 201, body: { symbol: "BTCUSDT", side: "buy", qty: 0.5, price: 100.1, ts: 5 } };
  await open();
  fireEvent.change(screen.getByLabelText("Amount"), { target: { value: "0.5" } });
  fireEvent.click(screen.getByRole("button", { name: "Buy" }));
  await pass(0);
  expect(posted).toEqual([{ symbol: "BTCUSDT", side: "buy", qty: 0.5 }]);
  expect(screen.getByText("Bought 0.5 at 100.10.")).toBeTruthy();
  expect(within(screen.getByRole("table")).getByText("Buy")).toBeTruthy();
});

it("closes a short position by buying it back, to the last digit", async () => {
  answer = { status: 409, body: { detail: "There is no live price for BTCUSDT right now." } };
  await open(snapshot(100, -0.12345678));
  fireEvent.click(screen.getByRole("button", { name: "Close position" }));
  await pass(0);
  expect(posted).toEqual([{ symbol: "BTCUSDT", side: "buy", qty: 0.12345678 }]);
  expect(screen.getByText("There is no live price for BTCUSDT right now.")).toBeTruthy();
});

it.each(["", "0", "-1"])("offers no order for the amount %j", async (value) => {
  await open();
  fireEvent.change(screen.getByLabelText("Amount"), { target: { value } });
  expect(screen.getByRole<HTMLButtonElement>("button", { name: "Buy" }).disabled).toBe(true);
  expect(screen.getByRole<HTMLButtonElement>("button", { name: "Close position" }).disabled).toBe(true);
});
