from fastapi import APIRouter, Depends, HTTPException

from app.config import settings
from app.db import repository
from app.feed.manager import FeedManager
from app.schemas import BookLevel, Metrics, OrderBook, SymbolList

router = APIRouter(prefix="/api")


def get_manager() -> FeedManager:
    from app.main import manager

    return manager


@router.get("/health")
async def health():
    return {"status": "ok", "symbols": settings.symbol_list,
            "cache_backend": get_manager().cache.backend}


@router.get("/symbols", response_model=SymbolList)
async def symbols(manager: FeedManager = Depends(get_manager)):
    return SymbolList(symbols=manager.list_symbols())


@router.get("/metrics/{symbol}", response_model=Metrics)
async def metrics(symbol: str, manager: FeedManager = Depends(get_manager)):
    symbol = symbol.upper()
    m = manager.latest(symbol)
    if m is None:
        raise HTTPException(404, f"symbol {symbol} not tracked")
    return m


@router.get("/orderbook/{symbol}", response_model=OrderBook)
async def orderbook(symbol: str, manager: FeedManager = Depends(get_manager)):
    symbol = symbol.upper()
    book = await manager.cache.get_book(symbol)
    if book is None:
        raise HTTPException(404, f"no cached book for {symbol}")
    return book


@router.get("/history/{symbol}")
async def history(symbol: str, limit: int = 200, manager: FeedManager = Depends(get_manager)):
    symbol = symbol.upper()
    rows = await repository.get_history(symbol, limit)
    return [
        {"ts": r.ts, "price": r.price, "qty": r.qty, "side": r.side}
        for r in rows
    ]


@router.get("/trades/{symbol}")
async def recent_trades(symbol: str, limit: int = 50, manager: FeedManager = Depends(get_manager)):
    symbol = symbol.upper()
    trades = await manager.cache.get_recent_trades(symbol, limit)
    return [t.model_dump() for t in trades]
