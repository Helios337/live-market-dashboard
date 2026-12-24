import type { BookLevel, OrderBook as Book } from "../api";
import { fmt } from "../format";

const TOP_N = 10;

export function OrderBook({ book, decimals }: { book: Book | null; decimals: number }) {
  const bids = (book?.bids ?? []).slice(0, TOP_N);
  const asks = (book?.asks ?? []).slice(0, TOP_N);
  const maxSize = Math.max(1e-6, ...[...bids, ...asks].map((l) => l.size));

  const side = (title: string, kind: "bid" | "ask", levels: BookLevel[]) => (
    <div>
      <div className="book-head">{title}</div>
      {levels.map((l, i) => (
        <div className={`book-row ${kind}`} key={i}>
          <div className="depth" style={{ width: `${(l.size / maxSize) * 100}%` }} />
          <span className="px">{fmt(l.price, decimals)}</span>
          <span className="sz">{fmt(l.size, 4)}</span>
        </div>
      ))}
    </div>
  );

  return (
    <section className="panel">
      <h2>Order book</h2>
      <div className="book-cols">
        {side("Bids", "bid", bids)}
        {side("Asks", "ask", asks)}
      </div>
    </section>
  );
}
