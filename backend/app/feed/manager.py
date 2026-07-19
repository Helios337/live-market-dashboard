import asyncio
import json
import time

from app.cache.cache import Cache
from app.db import repository
from app.db.session import init_db
from app.feed import make_feed
from app.schemas import Metrics, OrderBook, Trade
from app.services import metrics as mcalc
from app.services.paper import PaperAccount


class SymbolState:
    def __init__(self, symbol: str) -> None:
        self.symbol = symbol
        self.book: OrderBook | None = None
        self.metrics = mcalc.MetricsCalc()
        self.paper = PaperAccount()
        self.latest_metrics: Metrics | None = None
        self.subscribers: list[asyncio.Queue] = []
        self._task: asyncio.Task | None = None


class FeedManager:
    """Owns one feed per symbol. For each tick: updates book + paper,
    computes metrics, caches book + trades, persists to DB, and fans
    out a snapshot to all in-process WS subscribers."""

    def __init__(self) -> None:
        self.cache = Cache()
        self.states: dict[str, SymbolState] = {}
        self._latency_base_ms = 1.5  # simulated processing latency

    async def start(self, symbols: list[str]) -> None:
        # (Re)initialize the cache so a restart after stop() works.
        self.cache = Cache()
        await self.cache.ensure()
        await init_db()
        self.states = {}
        for sym in symbols:
            state = SymbolState(sym)
            self.states[sym] = state
            state._task = asyncio.create_task(self._run_symbol(state))

    async def stop(self) -> None:
        for st in self.states.values():
            if st._task:
                st._task.cancel()
        await self.cache.close()

    async def _run_symbol(self, state: SymbolState) -> None:
        feed = make_feed(state.symbol)

        async def on_trade(t: Trade) -> None:
            recv = time.time()
            # simulated processing latency: small jitter so avg/p95 differ
            jitter = self._latency_base_ms + __import__("random").uniform(0, 3.0)
            state.metrics.record_latency(jitter)
            state.metrics.record_volume(t.ts, t.qty)
            state.paper.apply_fill(t.price, t.qty, t.side)
            await self.cache.push_trade(t)
            await repository.save_trade(t)

        async def on_book(b: OrderBook) -> None:
            state.book = b
            await self.cache.set_book(b)
            mid = b.mid
            if mid is not None:
                await repository.save_snapshot(b.symbol, b.ts, mid, b.best_bid, b.best_ask)
            await self._emit(state)

        try:
            await feed.run(on_trade, on_book)
        except asyncio.CancelledError:
            raise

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
            volume_window=round(state.metrics.volume(), 4),
            position=round(state.paper.position, 4),
            avg_entry=round(state.paper.avg_entry, 2) if state.paper.avg_entry else None,
            realized_pnl=round(state.paper.realized_pnl, 2),
            unrealized_pnl=round(state.paper.unrealized(mark), 2) if mark else 0.0,
        )
        state.latest_metrics = m
        payload = json.dumps({"book": b.model_dump(), "metrics": m.model_dump()})
        for q in list(state.subscribers):
            await q.put(payload)

    # --- subscriber API (used by WS handler) ---
    def subscribe(self, symbol: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=256)
        self.states[symbol].subscribers.append(q)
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
