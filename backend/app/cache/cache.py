import json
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

    async def set_book(self, book: OrderBook) -> None:
        await self._r.set(f"book:{book.symbol}", book.model_dump_json())

    async def get_book(self, symbol: str) -> Optional[OrderBook]:
        raw = await self._r.get(f"book:{symbol}")
        if not raw:
            return None
        return OrderBook.model_validate_json(raw)

    async def push_trade(self, trade: Trade, maxlen: int = 500) -> None:
        await self._r.rpush(f"trades:{trade.symbol}", trade.model_dump_json())
        await self._r.ltrim(f"trades:{trade.symbol}", -maxlen, -1)

    async def get_recent_trades(self, symbol: str, limit: int = 50) -> list[Trade]:
        raws = await self._r.lrange(f"trades:{symbol}", -limit, -1)
        return [Trade.model_validate_json(r) for r in raws]

    async def publish(self, symbol: str, payload: str) -> None:
        # used by manager to fan out to subscribers via Redis pub/sub
        await self._r.publish(f"stream:{symbol}", payload)

    async def subscribe(self, symbol: str):
        pubsub = self._r.pubsub()
        await pubsub.subscribe(f"stream:{symbol}")
        return pubsub

    async def close(self) -> None:
        await self._r.aclose()
