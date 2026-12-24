import { fmt } from "../format";

const time = (ts: number) => new Date(ts).toLocaleTimeString();

/** What both charts share, so that their time axes line up. */
export const MARGIN = { top: 5, right: 10, left: 0, bottom: 0 };
export const GRID = { stroke: "#262c36", vertical: false };
export const TIME_AXIS = {
  dataKey: "ts",
  type: "number" as const,
  domain: ["dataMin", "dataMax"],
  tickFormatter: time,
  minTickGap: 60,
  tick: { fill: "#8b949e", fontSize: 11 },
  stroke: "#30363d",
};
export const VALUE_AXIS = { tick: { fill: "#8b949e", fontSize: 11 }, stroke: "#30363d" };
export const TOOLTIP = {
  contentStyle: { background: "#0d1117", border: "1px solid #30363d" },
  itemStyle: { color: "#c9d1d9" },
  labelFormatter: time,
  isAnimationActive: false,
};
/** Room for the longest label: seven digits of a price need more than two. */
export const axisWidth = (highest: number, decimals: number) => fmt(highest, decimals).length * 6.5 + 12;
