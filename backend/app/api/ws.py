import json

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from app.feed.manager import FeedManager

router = APIRouter()


def get_manager() -> FeedManager:
    from app.main import manager

    return manager


@router.websocket("/ws/stream/{symbol}")
async def stream(ws: WebSocket, symbol: str, manager: FeedManager = Depends(get_manager)):
    symbol = symbol.upper()
    if symbol not in manager.states:
        await ws.accept()
        await ws.send_json({"error": f"symbol {symbol} not tracked"})
        await ws.close()
        return
    await ws.accept()
    q = manager.subscribe(symbol)
    # send the most recent snapshot immediately if available
    last = manager.latest(symbol)
    if last is not None and manager.states[symbol].book is not None:
        payload = json.dumps({
            "book": manager.states[symbol].book.model_dump(),
            "metrics": last.model_dump(),
        })
        await ws.send_text(payload)
    try:
        while True:
            payload = await q.get()
            await ws.send_text(payload)
    except WebSocketDisconnect:
        pass
    finally:
        manager.unsubscribe(symbol, q)
