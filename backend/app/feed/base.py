from abc import ABC, abstractmethod
import time
from typing import Awaitable, Callable

from app.schemas import OrderBook, Trade

FeedTrade = Callable[[Trade], Awaitable[None]]
FeedBook = Callable[[OrderBook], Awaitable[None]]


class Feed(ABC):
    """A market feed emits trades and order books for one symbol."""

    def __init__(self, symbol: str) -> None:
        self.symbol = symbol

    @abstractmethod
    async def run(self, on_trade: FeedTrade, on_book: FeedBook) -> None:
        """Run forever, calling callbacks for each trade/book."""
        raise NotImplementedError
