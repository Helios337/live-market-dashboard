from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.auth import require_api_key
from app.db import repository
from app.feed.manager import OrderRejected
from app.schemas import Metrics, Order, OrderBook, OrderIn, Snapshot, SymbolList
from app.state import manager

# /api/health stays public so load balancers and container healthchecks
# work even when API_KEY is configured.
router = APIRouter(prefix="/api")

# All other /api endpoints require the API key when one is configured.
protected = APIRouter(prefix="/api", dependencies=[Depends(require_api_key)])


@router.get("/health")
async def health():
    # Always 200: a silent exchange is no reason to restart the container.
    stale = manager.stale_symbols()
    return {"status": "degraded" if stale else "ok", "symbols": manager.list_symbols(),
            "stale_symbols": stale, "cache_backend": manager.cache.backend}


@protected.get("/symbols", response_model=SymbolList)
async def symbols():
    return SymbolList(symbols=manager.list_symbols())


@protected.get("/metrics/{symbol}", response_model=Metrics)
async def metrics(symbol: str):
    symbol = symbol.upper()
    m = manager.latest(symbol)
    if m is None:
        raise HTTPException(404, f"symbol {symbol} not tracked")
    return m


@protected.get("/orderbook/{symbol}", response_model=OrderBook)
async def orderbook(symbol: str):
    symbol = symbol.upper()
    book = await manager.cache.get_book(symbol)
    if book is None:
        raise HTTPException(404, f"no cached book for {symbol}")
    return book


@protected.get("/history/{symbol}")
async def history(symbol: str, limit: int = Query(200, ge=1, le=2000)):
    symbol = symbol.upper()
    rows = await repository.get_history(symbol, limit)
    return [
        {"ts": r.ts, "price": r.price, "qty": r.qty, "side": r.side}
        for r in rows
    ]


@protected.get("/trades/{symbol}")
async def recent_trades(symbol: str, limit: int = Query(50, ge=1, le=500)):
    symbol = symbol.upper()
    trades = await manager.cache.get_recent_trades(symbol, limit)
    return [t.model_dump() for t in trades]


@protected.get("/snapshots/{symbol}", response_model=list[Snapshot])
async def snapshots(symbol: str, limit: int = Query(300, ge=1, le=2000)):
    return await repository.get_snapshots(symbol.upper(), limit)


@protected.get("/orders/{symbol}", response_model=list[Order])
async def orders(symbol: str, limit: int = Query(50, ge=1, le=500)):
    return await repository.get_orders(symbol.upper(), limit)


@protected.post("/orders", response_model=Order, status_code=201)
async def place_order(order: OrderIn):
    order.symbol = order.symbol.upper()
    if order.symbol not in manager.states:
        raise HTTPException(404, f"symbol {order.symbol} not tracked")
    try:
        return await manager.place_order(order)
    except OrderRejected as exc:
        raise HTTPException(409, str(exc)) from exc
