import { useEffect, useState } from "react";
import { connectStream, fetchSymbols, type ChartPoint, type Snapshot } from "./api";

const RETRY_MS = 1500;
/** Without a new frame for this long, the prices on screen are old. */
export const SILENT_MS = 3000;
const CHART_POINTS = 300;

export type Status = "live" | "silent" | "offline";

/** One point per second; between those, the last one follows the price. */
export function extend(chart: ChartPoint[], { metrics: m, chart: earlier }: Snapshot): ChartPoint[] {
  const points = earlier ?? chart;
  const now = { ts: m.ts, mid: m.mid, volume: m.volume_window };
  const [before, last] = points.slice(-2);
  const sameSecond = last && before && last.ts - before.ts < 1000;
  return [...(sameSecond ? points.slice(0, -1) : points), now].slice(-CHART_POINTS);
}

/** Everything the page shows about one symbol, kept connected. */
export function useMarket() {
  const [symbols, setSymbols] = useState<string[]>([]);
  const [chosen, setChosen] = useState<string | null>(null);
  const [online, setOnline] = useState(false);
  const [silent, setSilent] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [feed, setFeed] = useState<{ snapshot: Snapshot | null; chart: ChartPoint[] }>({ snapshot: null, chart: [] });
  // The server decides what is tracked, so nothing is assumed before it answers.
  const active = chosen && symbols.includes(chosen) ? chosen : (symbols[0] ?? null);

  // While there is no connection, ask until the server answers. After a restart
  // it may track other symbols.
  useEffect(() => {
    if (online) return;
    let timer: ReturnType<typeof setTimeout>;
    let closed = false;
    const ask = () =>
      fetchSymbols()
        .then((s) => {
          if (closed) return;
          setSymbols(s);
          setProblem(null);
        })
        .catch((e: Error) => {
          if (closed) return;
          setProblem(e.message);
          timer = setTimeout(ask, RETRY_MS);
        });
    ask();
    return () => {
      closed = true;
      clearTimeout(timer);
    };
  }, [online]);

  useEffect(() => {
    if (!active) return;
    setFeed({ snapshot: null, chart: [] });
    let ws: WebSocket;
    let retry: ReturnType<typeof setTimeout>;
    let watchdog: ReturnType<typeof setTimeout>;
    let closed = false;
    const expectFrame = () => {
      setSilent(false);
      clearTimeout(watchdog);
      watchdog = setTimeout(() => setSilent(true), SILENT_MS);
    };
    const connect = () => {
      ws = connectStream(
        active,
        (s) => {
          if (closed) return;
          expectFrame();
          setFeed((f) => ({ snapshot: s, chart: extend(f.chart, s) }));
        },
        (ok) => {
          if (closed) return;
          setOnline(ok);
          if (ok) expectFrame();
          else retry = setTimeout(connect, RETRY_MS);
        }
      );
    };
    connect();
    return () => {
      closed = true;
      clearTimeout(retry);
      clearTimeout(watchdog);
      ws.close();
    };
  }, [active]);

  const status: Status = !online ? "offline" : silent ? "silent" : "live";
  return { symbols, active, choose: setChosen, status, problem, ...feed };
}
