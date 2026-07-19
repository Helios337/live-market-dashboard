import React, { useEffect, useRef, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { connectStream, fetchSymbols, type Snapshot, type OrderBook, type Metrics } from "../api";

export function VolumeChart({ metrics }: { metrics: Metrics | null }) {
  return (
    <div className="chart">
      <h3>Volume (rolling 10s)</h3>
      <ResponsiveContainer width="100%" height={160}>
        <BarChart data={[{ name: "vol", v: metrics?.volume_window ?? 0 }]}>
          <CartesianGrid strokeDasharray="3 3" stroke="#222" />
          <XAxis dataKey="name" hide />
          <YAxis tick={{ fill: "#aaa", fontSize: 11 }} width={48} />
          <Tooltip contentStyle={{ background: "#111", border: "1px solid #333" }} cursor={{ fill: "#ffffff10" }} />
          <Bar dataKey="v" fill="#f6ad55" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function SymbolPicker({ symbols, active, onSelect }: { symbols: string[]; active: string; onSelect: (s: string) => void }) {
  return (
    <div className="symbols">
      {symbols.map((s) => (
        <button key={s} className={s === active ? "sym active" : "sym"} onClick={() => onSelect(s)}>
          {s}
        </button>
      ))}
    </div>
  );
}
