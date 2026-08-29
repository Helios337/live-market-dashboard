import asyncio

import pytest
from starlette.testclient import TestClient

from app.feed.manager import FeedManager, SymbolState
from app.main import app
from app.schemas import BookLevel, OrderBook


def test_ws_stream_receives_live_frames():
    # manager fixture is already started (see conftest). Use TestClient which
    # runs the ASGI app (and its lifespan) to open a real WebSocket.
    with TestClient(app) as client:  # triggers lifespan start/stop
        with client.websocket_connect("/ws/stream/BTCUSDT") as ws:
            msg = ws.receive_json()
            assert "book" in msg
            assert "metrics" in msg
            assert msg["book"]["symbol"] == "BTCUSDT"
            assert msg["book"]["best_ask"] > msg["book"]["best_bid"]


def test_ws_unknown_symbol_errors():
    with TestClient(app) as client:
        with client.websocket_connect("/ws/stream/NOPEUSDT") as ws:
            msg = ws.receive_json()
            assert "error" in msg


async def test_slow_subscriber_drops_frames_without_blocking():
    """A subscriber whose queue is full must not stall the feed loop; the
    frame is dropped for that subscriber and counted."""
    manager = FeedManager()
    state = SymbolState("BTCUSDT")
    manager.states["BTCUSDT"] = state
    state.book = OrderBook(
        symbol="BTCUSDT", ts=1,
        bids=[BookLevel(price=99.0, size=1.0)],
        asks=[BookLevel(price=101.0, size=1.0)],
    )
    q = manager.subscribe("BTCUSDT")
    for _ in range(q.maxsize):
        q.put_nowait("stale")
    # with the old `await q.put(...)` this would hang forever on a full queue
    await asyncio.wait_for(manager._emit(state), timeout=1.0)
    assert state.dropped_frames == 1
    manager.unsubscribe("BTCUSDT", q)


async def test_start_rejects_invalid_symbols():
    manager = FeedManager()
    with pytest.raises(ValueError, match="invalid symbol format"):
        await manager.start(["BTCUSDT", "bad symbol!"])


async def test_start_rejects_too_many_symbols():
    manager = FeedManager()
    many = [f"SYM{i}" for i in range(21)]
    with pytest.raises(ValueError, match="too many symbols"):
        await manager.start(many)


async def test_start_rejects_empty_symbols():
    manager = FeedManager()
    with pytest.raises(ValueError, match="no symbols"):
        await manager.start([])


async def test_start_dedupes_symbols():
    manager = FeedManager()
    await manager.start(["BTCUSDT", "BTCUSDT", "ETHUSDT"])
    try:
        assert manager.list_symbols() == ["BTCUSDT", "ETHUSDT"]
    finally:
        await manager.stop()
