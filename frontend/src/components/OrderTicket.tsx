import { useEffect, useState } from "react";
import { fetchOrders, placeOrder, type Order, type Side } from "../api";
import { amount, fmt } from "../format";

interface Props {
  symbol: string;
  position: number;
  decimals: number;
  live: boolean;
}

/** Places paper orders at the market price. No real money is involved. */
export function OrderTicket({ symbol, position, decimals, live }: Props) {
  const [text, setText] = useState("1");
  const [orders, setOrders] = useState<Order[]>([]);
  const [sending, setSending] = useState(false);
  const [message, setMessage] = useState<{ text: string; failed: boolean } | null>(null);
  const qty = Number(text);

  useEffect(() => {
    let left = false;
    fetchOrders(symbol)
      .then((o) => !left && setOrders(o))
      .catch(() => {});
    return () => {
      left = true;
    };
  }, [symbol]);

  const send = async (side: Side, qty: number) => {
    setSending(true);
    setMessage(null);
    try {
      const order = await placeOrder({ symbol, side, qty });
      setOrders((o) => [...o, order].slice(-5));
      setMessage({ text: `${side === "buy" ? "Bought" : "Sold"} ${amount(order.qty)} at ${fmt(order.price, decimals)}.`, failed: false });
    } catch (e) {
      setMessage({ text: e instanceof Error ? e.message : "The order was not placed.", failed: true });
    } finally {
      setSending(false);
    }
  };

  const off = sending || !live;
  return (
    <section className="panel" aria-labelledby="ticket-title">
      <h2 id="ticket-title">Paper trading</h2>
      <div className="ticket">
        <label>
          Amount
          <input type="number" min="0" step="any" inputMode="decimal" value={text} onChange={(e) => setText(e.target.value)} />
        </label>
        <button className="buy" disabled={off || !(qty > 0)} onClick={() => send("buy", qty)}>Buy</button>
        <button className="sell" disabled={off || !(qty > 0)} onClick={() => send("sell", qty)}>Sell</button>
        <button disabled={off || position === 0} onClick={() => send(position > 0 ? "sell" : "buy", Math.abs(position))}>Close position</button>
      </div>
      <p role="status" className={message?.failed ? "note neg" : "note"}>
        {message?.text ?? "Orders fill at once against the order book. No real money."}
      </p>
      {orders.length > 0 && (
        <table>
          <caption>Latest orders</caption>
          <thead>
            <tr><th>Time</th><th>Side</th><th className="num">Amount</th><th className="num">Price</th></tr>
          </thead>
          <tbody>
            {[...orders].reverse().map((o) => (
              <tr key={o.ts}>
                <td>{new Date(o.ts).toLocaleTimeString()}</td>
                <td className={o.side === "buy" ? "pos" : "neg"}>{o.side === "buy" ? "Buy" : "Sell"}</td>
                <td className="num">{amount(o.qty)}</td>
                <td className="num">{fmt(o.price, decimals)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
