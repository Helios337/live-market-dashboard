import React, { useEffect, useMemo, useRef, useState } from "react";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, BarChart, Bar, CartesianGrid } from "recharts";
import type { OrderBook, Metrics } from "../api";

const TOP_N = 10;

export function OrderBook({ book }: { book: OrderBook | null }) {
  const bids = (book?.bids ?? []).slice(0, TOP_N);
  const asks = (book?.asks ?? []).slice(0, TOP_N);
  const maxSize = useMemo(() => {
    const all = [...bids, ...asks].map((l) => l.size);
    return Math.max(1e-6, ...all);
  }, [bids, asks]);

  return (
    <div className="book">
      <h3>Order Book</h3>
      <div className="book-cols">
        <div className="book-side">
          <div className="book-head">Bids</div>
          {bids.map((l, i) => (
            <div className="book-row bid" key={`b${i}`}>
              <div className="depth" style={{ width: `${(l.size / maxSize) * 100}%` }} />
              <span className="px">{l.price.toFixed(2)}</span>
              <span className="sz">{l.size.toFixed(4)}</span>
            </div>
          ))}
        </div>
        <div className="book-side">
          <div className="book-head">Asks</div>
          {asks.map((l, i) => (
            <div className="book-row ask" key={`a${i}`}>
              <div className="depth ask" style={{ width: `${(l.size / maxSize) * 100}%` }} />
              <span className="px">{l.price.toFixed(2)}</span>
              <span className="sz">{l.size.toFixed(4)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
