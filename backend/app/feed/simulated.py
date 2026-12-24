import asyncio
import random
import time
import zlib

from app.feed.base import Feed
from app.schemas import BookLevel, OrderBook, Trade


class SimulatedFeed(Feed):
    """Deterministic random-walk order book + trade stream.
    No network; emits a full book and 1-3 trades every ~100ms.
    Seeded per symbol so runs are reproducible (hash() would not do: Python
    salts it anew in every process)."""

    def __init__(self, symbol: str, seed: int | None = None, tick_ms: float = 100) -> None:
        super().__init__(symbol)
        self._rng = random.Random(seed if seed is not None else zlib.crc32(symbol.encode()))
        self.tick_ms = tick_ms
        self.mid = self._rng.uniform(100, 5000)

    async def run(self, on_trade, on_book) -> None:
        while True:
            # random walk the mid
            self.mid *= 1 + self._rng.uniform(-0.0004, 0.0004)
            ts = int(time.time() * 1000)
            half = max(0.01, self.mid * 0.0002)
            bids = [
                BookLevel(price=round(self.mid - half * (i + 1), 2),
                          size=round(self._rng.uniform(0.1, 5.0), 4))
                for i in range(20)
            ]
            asks = [
                BookLevel(price=round(self.mid + half * (i + 1), 2),
                          size=round(self._rng.uniform(0.1, 5.0), 4))
                for i in range(20)
            ]
            book = OrderBook(symbol=self.symbol, ts=ts, bids=bids, asks=asks)
            await on_book(book)

            # emit a few trades around the mid
            for _ in range(self._rng.randint(1, 3)):
                side = self._rng.choice(["buy", "sell"])
                price = round(self.mid * (1 + self._rng.uniform(-0.0001, 0.0001)), 2)
                qty = round(self._rng.uniform(0.01, 1.5), 4)
                await on_trade(Trade(symbol=self.symbol, ts=ts, price=price, qty=qty, side=side))

            await asyncio.sleep(self.tick_ms / 1000.0)
