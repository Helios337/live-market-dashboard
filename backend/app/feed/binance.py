import asyncio
import json
import time

from app.feed.base import Feed
from app.schemas import BookLevel, OrderBook, Trade


class BinanceFeed(Feed):
    """Live public Binance combined stream: <sym>@trade + <sym>@depth20@100ms.
    Requires network; used when FEED=binance."""

    WS_URL = "wss://stream.binance.com:9443/stream"

    def __init__(self, symbol: str) -> None:
        super().__init__(symbol)
        self.lower = symbol.lower()

    async def run(self, on_trade, on_book) -> None:
        try:
            import websockets
        except ImportError:
            raise RuntimeError("websockets not installed for binance feed")
        url = f"{self.WS_URL}?streams={self.lower}@trade/{self.lower}@depth20@100ms"
        async with websockets.connect(url) as ws:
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
