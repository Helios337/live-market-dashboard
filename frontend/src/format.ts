import type { OrderBook } from "./api";

/** Decimals the market quotes in, at least 2: 97,150.25 needs two, a coin at 0.00001234 needs eight. */
export function priceDecimals(book: OrderBook | null): number {
  const used = [...(book?.bids ?? []), ...(book?.asks ?? [])].map(
    (l) => l.price.toFixed(8).replace(/0+$/, "").split(".")[1].length
  );
  return Math.max(2, ...used);
}

export function fmt(n: number | null, d = 2): string {
  // `|| 0` turns -0 into 0.
  return n === null ? "-" : (n || 0).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
}

/** An amount without needless zeros: 0.5, not 0.50000000. */
export const amount = (n: number) => (n || 0).toLocaleString("en-US", { maximumFractionDigits: 8 });
