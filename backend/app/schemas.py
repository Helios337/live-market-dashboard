from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field

Side = Literal["buy", "sell"]


class BookLevel(BaseModel):
    price: float
    size: float


class OrderBook(BaseModel):
    symbol: str
    ts: int
    bids: list[BookLevel]
    asks: list[BookLevel]

    @computed_field
    @property
    def best_bid(self) -> float | None:
        return self.bids[0].price if self.bids else None

    @computed_field
    @property
    def best_ask(self) -> float | None:
        return self.asks[0].price if self.asks else None

    @computed_field
    @property
    def mid(self) -> float | None:
        if self.best_bid is None or self.best_ask is None:
            return None
        return (self.best_bid + self.best_ask) / 2.0

    @computed_field
    @property
    def spread(self) -> float | None:
        if self.best_bid is None or self.best_ask is None:
            return None
        return self.best_ask - self.best_bid


class Trade(BaseModel):
    symbol: str
    ts: int
    price: float
    qty: float
    side: Side


class Snapshot(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    symbol: str
    ts: int
    mid: float
    bid: float
    ask: float


class OrderIn(BaseModel):
    """A paper order at the market price."""

    symbol: str
    side: Side
    qty: float = Field(ge=1e-8, le=1e9)


class Order(OrderIn):
    model_config = ConfigDict(from_attributes=True)

    ts: int
    price: float  # average over the book levels it was filled from


class ChartPoint(BaseModel):
    ts: int
    mid: float | None
    volume: float


class Metrics(BaseModel):
    symbol: str
    ts: int
    mid: float | None = None
    spread: float | None = None
    best_bid: float | None = None
    best_ask: float | None = None
    latency_ms_avg: float | None = None
    latency_ms_p95: float | None = None
    volume_window: float = 0.0
    position: float = 0.0
    avg_entry: float | None = None
    realized_pnl: float = 0.0
    unrealized_pnl: float = 0.0


class SymbolList(BaseModel):
    symbols: list[str]
