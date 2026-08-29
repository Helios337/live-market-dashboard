import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.status import WS_1008_POLICY_VIOLATION

from app.api.auth import ws_authorized
from app.state import manager

router = APIRouter()


@router.websocket("/ws/stream/{symbol}")
async def stream(ws: WebSocket, symbol: str):
    symbol = symbol.upper()
    if not ws_authorized(ws):
        # reject during the handshake, before accepting the socket
        await ws.close(code=WS_1008_POLICY_VIOLATION)
        return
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
