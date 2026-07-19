from pydantic import BaseModel, computed_field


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
    side: str  # "buy" or "sell"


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


class SnapshotOut(BaseModel):
    book: OrderBook
    metrics: Metrics


class SymbolList(BaseModel):
    symbols: list[str]
