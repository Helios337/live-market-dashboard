import asyncio

from fastapi import APIRouter, WebSocket
from starlette.status import WS_1008_POLICY_VIOLATION

from app.api.auth import ws_authorized
from app.state import manager

router = APIRouter()


async def _forward(ws: WebSocket, q: asyncio.Queue) -> None:
    while True:
        await ws.send_text(await q.get())


@router.websocket("/ws/stream/{symbol}")
async def stream(ws: WebSocket, symbol: str):
    symbol = symbol.upper()
    if not ws_authorized(ws):
        # reject during the handshake, before accepting the socket
        await ws.close(code=WS_1008_POLICY_VIOLATION)
        return
    await ws.accept()
    if symbol not in manager.states:
        await ws.send_json({"error": f"symbol {symbol} not tracked"})
        await ws.close()
        return
    q = manager.subscribe(symbol)
    sender = asyncio.create_task(_forward(ws, q))
    try:
        # Clients send nothing, so this waits until they are gone. Waiting for
        # a failed send instead would never end while the market is silent.
        async for _ in ws.iter_text():
            pass
    finally:
        manager.unsubscribe(symbol, q)
        sender.cancel()
        await asyncio.gather(sender, return_exceptions=True)
