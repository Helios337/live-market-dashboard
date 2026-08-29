import asyncio
import json
import logging
import time

from app.feed.base import Feed
from app.schemas import BookLevel, OrderBook, Trade

logger = logging.getLogger(__name__)


class BinanceFeed(Feed):
    """Live public Binance combined stream: <sym>@trade + <sym>@depth20@100ms.
    Requires network; used when FEED=binance. Reconnects with exponential
    backoff so a network blip does not permanently kill the feed."""

    WS_URL = "wss://stream.binance.com:9443/stream"
    MAX_BACKOFF_S = 30.0

    def __init__(self, symbol: str) -> None:
        super().__init__(symbol)
        self.lower = symbol.lower()

    def _url(self) -> str:
        return f"{self.WS_URL}?streams={self.lower}@trade/{self.lower}@depth20@100ms"

    async def _pump(self, ws, on_trade, on_book) -> None:
        async for raw in ws:
            msg = json.loads(raw)
            stream = msg.get("stream", "")
            data = msg.get("data", {})
            if stream.endswith("@trade"):
                await on_trade(Trade(
                    symbol=self.symbol,
                    ts=data["T"],
                    price=float(data["p"]),
                    qty=float(data["q"]),
                    side="buy" if data["m"] is False else "sell",
                ))
            elif stream.endswith("@depth20@100ms"):
                ts = int(time.time() * 1000)
                bids = [BookLevel(price=float(p), size=float(s))
                        for p, s in data.get("bids", [])]
                asks = [BookLevel(price=float(p), size=float(s))
                        for p, s in data.get("asks", [])]
                await on_book(OrderBook(symbol=self.symbol, ts=ts, bids=bids, asks=asks))

    async def run(self, on_trade, on_book) -> None:
        try:
            import websockets
        except ImportError:
            raise RuntimeError("websockets not installed for binance feed")

        backoff = 1.0
        while True:
            try:
                async with websockets.connect(self._url()) as ws:
                    backoff = 1.0  # connected cleanly: reset backoff
                    await self._pump(ws, on_trade, on_book)
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.warning(
                    "binance feed %s disconnected, retrying in %.1fs",
                    self.symbol, backoff, exc_info=True,
                )
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, self.MAX_BACKOFF_S)
