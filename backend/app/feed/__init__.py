from app.config import settings
from app.feed.base import Feed
from app.feed.simulated import SimulatedFeed
from app.feed.binance import BinanceFeed


def make_feed(symbol: str) -> Feed:
    if settings.feed == "binance":
        return BinanceFeed(symbol)
    return SimulatedFeed(symbol)
