import { expect, it } from "vitest";
import type { ChartPoint, Snapshot } from "./api";
import { extend } from "./useMarket";

const frame = (ts: number, chart?: ChartPoint[]) => ({ metrics: { ts, mid: ts, volume_window: 0 }, chart }) as unknown as Snapshot;
const draw = (...frames: Snapshot[]) => frames.reduce<ChartPoint[]>(extend, []).map((p) => p.ts);

it("keeps one chart point per second and lets the last one move", () => {
  expect(draw(frame(0), frame(100), frame(200))).toEqual([0, 200]);
  expect(draw(frame(0), frame(500), frame(1000), frame(1100), frame(1900), frame(2050), frame(2100))).toEqual([0, 1000, 2050, 2100]);
});

it("starts with what happened before the page was opened", () => {
  const earlier = [1000, 2000, 3000].map((ts) => ({ ts, mid: ts, volume: 0 }));
  expect(draw(frame(3100, earlier), frame(3200))).toEqual([1000, 2000, 3000, 3200]);
});

it("does not grow without end", () => {
  const earlier = Array.from({ length: 300 }, (_, i) => ({ ts: i * 1000, mid: 1, volume: 0 }));
  expect(draw(frame(300_000, earlier))).toHaveLength(300);
});
