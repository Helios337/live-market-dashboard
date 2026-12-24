from collections import defaultdict
from typing import Optional

import redis.asyncio as aioredis

from app.config import settings
from app.schemas import OrderBook, Trade


class Cache:
    """Redis-backed cache. Uses real redis when REDIS_URL is set,
    otherwise an in-process fakeredis so the app runs with zero deps."""

    def __init__(self) -> None:
        if settings.use_redis:
            self._r = aioredis.from_url(settings.redis_url, decode_responses=True)
        else:
            import fakeredis.aioredis as fake

            self._r = fake.FakeRedis(decode_responses=True)
        self._backend = "redis" if settings.use_redis else "fakeredis"

    @property
    def backend(self) -> str:
        return self._backend

    async def ensure(self) -> None:
        # no-op handshake for redis/fakeredis compatibility
        await self._r.ping()

    async def store(self, books: list[OrderBook], trades: list[Trade], keep: int = 500) -> None:
        """Current books and new trades, in one round trip."""
        by_symbol: defaultdict[str, list[str]] = defaultdict(list)
        for trade in trades:
            by_symbol[trade.symbol].append(trade.model_dump_json())
        async with self._r.pipeline(transaction=False) as pipe:
            for book in books:
                pipe.set(f"book:{book.symbol}", book.model_dump_json())
            for symbol, rows in by_symbol.items():
                pipe.rpush(f"trades:{symbol}", *rows[-keep:])
                pipe.ltrim(f"trades:{symbol}", -keep, -1)
            await pipe.execute()

    async def get_book(self, symbol: str) -> Optional[OrderBook]:
        raw = await self._r.get(f"book:{symbol}")
        if not raw:
            return None
        return OrderBook.model_validate_json(raw)

    async def get_recent_trades(self, symbol: str, limit: int = 50) -> list[Trade]:
        raws = await self._r.lrange(f"trades:{symbol}", -limit, -1)
        return [Trade.model_validate_json(r) for r in raws]

    async def close(self) -> None:
        await self._r.aclose()
