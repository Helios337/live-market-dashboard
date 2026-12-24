import asyncio
import json
import logging
import re
import time
from collections import deque

from app.cache.cache import Cache
from app.db import repository
from app.db.session import init_db
from app.feed import make_feed
from app.schemas import ChartPoint, Metrics, Order, OrderBook, OrderIn, Snapshot, Trade
from app.services import metrics as mcalc
from app.services.paper import PaperAccount, fill_price
from app.services.writer import BatchWriter

logger = logging.getLogger(__name__)

# Exchange-style symbol format (e.g. BTCUSDT, ETHUSDT, 1000SHIBUSDT).
SYMBOL_RE = re.compile(r"^[A-Z0-9]{2,20}$")
MAX_SYMBOLS = 20
# Without a new book for this long, a price no longer counts as live.
STALE_MS = 5_000
# One point per second for the charts of a page that has just been opened.
CHART_STEP_MS = 1_000
CHART_POINTS = 300
# Frames a slow page may lag behind before it misses some (about a second).
MAX_BEHIND = 10
FEED_RESTART_S = 1.0


class OrderRejected(Exception):
    """The paper order was not placed; the message says why."""


class SymbolState:
    def __init__(self, symbol: str) -> None:
        self.symbol = symbol
        self.book: OrderBook | None = None
        self.metrics = mcalc.MetricsCalc()
        self.paper = PaperAccount()
        self.latest_metrics: Metrics | None = None
        self.chart: deque[ChartPoint] = deque(maxlen=CHART_POINTS)
        self.subscribers: list[asyncio.Queue] = []
        self.dropped_frames: int = 0
        self.order_lock = asyncio.Lock()
        self._task: asyncio.Task | None = None

    def is_live(self) -> bool:
        return self.book is not None and time.time() * 1000 - self.book.ts < STALE_MS


class FeedManager:
    """Owns one feed per symbol. Each tick updates the book, computes the
    metrics and fans out a snapshot to all in-process WS subscribers, all in
    memory. Cache and database are written in batches beside it."""

    def __init__(self) -> None:
        self.cache = Cache()
        self.states: dict[str, SymbolState] = {}
        self._to_cache = BatchWriter("cache", self._update_cache)
        self._to_db = BatchWriter("database", repository.save)

    async def start(self, symbols: list[str]) -> None:
        if not symbols:
            raise ValueError("no symbols configured (SYMBOLS is empty)")
        symbols = list(dict.fromkeys(symbols))  # dedupe, preserve order
        invalid = [s for s in symbols if not SYMBOL_RE.match(s)]
        if invalid:
            raise ValueError(f"invalid symbol format: {', '.join(invalid)}")
        if len(symbols) > MAX_SYMBOLS:
            raise ValueError(f"too many symbols: {len(symbols)} (max {MAX_SYMBOLS})")
        # (Re)initialize the cache so a restart after stop() works.
        self.cache = Cache()
        await self.cache.ensure()
        await init_db()
        self.states = {sym: SymbolState(sym) for sym in symbols}
        for state in self.states.values():
            # Orders are stored, so the paper account survives a restart.
            for order in await repository.get_orders(state.symbol):
                state.paper.apply_fill(order.price, order.qty, order.side)
        self._to_cache.start()
        self._to_db.start()
        for state in self.states.values():
            state._task = asyncio.create_task(self._run_symbol(state))

    async def stop(self) -> None:
        tasks = [st._task for st in self.states.values() if st._task]
        for t in tasks:
            t.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        await asyncio.gather(self._to_cache.stop(), self._to_db.stop())
        await self.cache.close()

    async def _update_cache(self, trades: list[Trade]) -> None:
        books = [st.book for st in self.states.values() if st.book is not None]
        await self.cache.store(books, trades)

    async def _run_symbol(self, state: SymbolState) -> None:
        feed = make_feed(state.symbol)

        async def on_trade(t: Trade) -> None:
            state.metrics.record_volume(t.ts, t.qty)
            self._to_cache.add(t)
            self._to_db.add(t)
            # From the trade's own time stamp until here. Never below zero,
            # which a local clock running behind the exchange would give.
            state.metrics.record_latency(max(0.0, time.time() * 1000 - t.ts))

        async def on_book(b: OrderBook) -> None:
            state.book = b
            await self._emit(state)

        while True:
            try:
                await feed.run(on_trade, on_book)
            except Exception:
                # Without this, a dead feed task fails silently and the symbol
                # just stops updating.
                logger.exception("feed for %s stopped unexpectedly, restarting", state.symbol)
            await asyncio.sleep(FEED_RESTART_S)

    async def place_order(self, wanted: OrderIn) -> Order:
        """Fills a paper order at once, at what the live book would charge."""
        state = self.states[wanted.symbol]
        # One at a time, so that the stored order is the one they were applied in.
        async with state.order_lock:
            if not state.is_live():
                raise OrderRejected(f"There is no live price for {wanted.symbol} right now.")
            qty = round(wanted.qty, 8)
            price = fill_price(state.book.asks if wanted.side == "buy" else state.book.bids, qty)
            if price is None:
                raise OrderRejected("The order book does not hold that much. Try a smaller amount.")
            order = Order(symbol=wanted.symbol, side=wanted.side, qty=qty, price=price, ts=int(time.time() * 1000))
            try:
                await repository.save_order(order)
            except Exception as exc:
                logger.exception("could not store an order")
                raise OrderRejected("The order could not be stored, so it was not placed.") from exc
            state.paper.apply_fill(order.price, order.qty, order.side)
            return order

    async def _emit(self, state: SymbolState) -> None:
        b = state.book
        if b is None:
            return
        avg = state.metrics.latency_avg()
        p95 = state.metrics.latency_p95()
        mark = b.mid
        m = Metrics(
            symbol=state.symbol,
            ts=b.ts,
            mid=mark,
            spread=b.spread,
            best_bid=b.best_bid,
            best_ask=b.best_ask,
            latency_ms_avg=round(avg, 3) if avg is not None else None,
            latency_ms_p95=round(p95, 3) if p95 is not None else None,
            volume_window=round(state.metrics.volume(b.ts), 4),
            position=round(state.paper.position, 8),
            avg_entry=round(state.paper.avg_entry, 8) if state.paper.avg_entry else None,
            realized_pnl=round(state.paper.realized_pnl, 2),
            unrealized_pnl=round(state.paper.unrealized(mark), 2) if mark else 0.0,
        )
        state.latest_metrics = m
        if not state.chart or b.ts - state.chart[-1].ts >= CHART_STEP_MS:
            state.chart.append(ChartPoint(ts=b.ts, mid=mark, volume=m.volume_window))
            if mark is not None:
                self._to_db.add(Snapshot(symbol=b.symbol, ts=b.ts, mid=mark, bid=b.best_bid, ask=b.best_ask))
        payload = json.dumps({"book": b.model_dump(), "metrics": m.model_dump()})
        for q in state.subscribers:
            # Never block the feed on a slow consumer. It misses the oldest
            # frame, not this one: old prices are of no use to anybody.
            if q.full():
                q.get_nowait()
                state.dropped_frames += 1
            q.put_nowait(payload)

    # --- subscriber API (used by WS handler) ---
    def subscribe(self, symbol: str) -> asyncio.Queue:
        """Starts with the latest frame, which also carries the chart so far."""
        st = self.states[symbol]
        q: asyncio.Queue = asyncio.Queue(maxsize=MAX_BEHIND)
        if st.latest_metrics is not None:
            q.put_nowait(json.dumps({
                "book": st.book.model_dump(),
                "metrics": st.latest_metrics.model_dump(),
                "chart": [p.model_dump() for p in st.chart],
            }))
        st.subscribers.append(q)
        return q

    def unsubscribe(self, symbol: str, q: asyncio.Queue) -> None:
        st = self.states.get(symbol)
        if st and q in st.subscribers:
            st.subscribers.remove(q)

    def latest(self, symbol: str) -> Metrics | None:
        st = self.states.get(symbol)
        return st.latest_metrics if st else None

    def list_symbols(self) -> list[str]:
        return list(self.states.keys())

    def stale_symbols(self) -> list[str]:
        return [sym for sym, st in self.states.items() if not st.is_live()]
