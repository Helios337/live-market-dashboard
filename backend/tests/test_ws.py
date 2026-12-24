import asyncio
import json
import time

import pytest
import uvicorn
import websockets
from starlette.testclient import TestClient

from app.feed.base import Feed
from app.feed.manager import FeedManager, SymbolState
from app.main import app
from app.main import manager as app_manager
from app.schemas import BookLevel, OrderBook, Trade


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
    for i in range(q.maxsize):
        q.put_nowait(f"old {i}")
    # with the old `await q.put(...)` this would hang forever on a full queue
    await asyncio.wait_for(manager._emit(state), timeout=1.0)
    assert state.dropped_frames == 1
    # the oldest frame is gone, the newest is there
    frames = [q.get_nowait() for _ in range(q.qsize())]
    assert frames[0] == "old 1"
    assert '"best_bid": 99.0' in frames[-1]
    manager.unsubscribe("BTCUSDT", q)


class SilentFeed(Feed):
    """Sends one book and one trade, then nothing more."""

    async def run(self, on_trade, on_book):
        now = int(time.time() * 1000)
        await on_book(OrderBook(symbol=self.symbol, ts=now, bids=[BookLevel(price=99, size=1)], asks=[BookLevel(price=101, size=1)]))
        await on_trade(Trade(symbol=self.symbol, ts=now - 2000, price=100, qty=1, side="buy"))
        await asyncio.Event().wait()


async def test_server_stops_with_a_page_open_and_a_silent_market(monkeypatch):
    # A real server and client: starlette's test client ends the handler itself.
    monkeypatch.setattr("app.feed.manager.make_feed", SilentFeed)
    server = uvicorn.Server(uvicorn.Config(app, port=0, log_level="warning"))
    running = asyncio.create_task(server.serve())
    while not server.started:
        await asyncio.sleep(0.01)
    port = server.servers[0].sockets[0].getsockname()[1]
    async with websockets.connect(f"ws://127.0.0.1:{port}/ws/stream/BTCUSDT") as page:
        await page.recv()
        assert len(app_manager.states["BTCUSDT"].subscribers) == 1
        server.should_exit = True
        await asyncio.wait_for(running, timeout=3)
    assert app_manager.states["BTCUSDT"].subscribers == []


async def test_new_page_gets_the_chart_so_far(app_manager):
    first = json.loads(app_manager.subscribe("BTCUSDT").get_nowait())
    assert first["chart"][-1]["mid"] > 0


async def test_latency_is_measured(monkeypatch):
    monkeypatch.setattr("app.feed.manager.make_feed", SilentFeed)
    manager = FeedManager()
    await manager.start(["BTCUSDT"])
    try:
        await asyncio.sleep(0.05)
        # the trade was two seconds old when it arrived
        assert 2000 <= manager.states["BTCUSDT"].metrics.latency_avg() < 3000
    finally:
        await manager.stop()


async def test_feed_restarts_after_a_crash(monkeypatch, caplog):
    class Crashing(SilentFeed):
        runs = 0

        async def run(self, on_trade, on_book):
            Crashing.runs += 1
            if Crashing.runs == 1:
                raise RuntimeError("unexpected message")
            await super().run(on_trade, on_book)

    monkeypatch.setattr("app.feed.manager.make_feed", Crashing)
    monkeypatch.setattr("app.feed.manager.FEED_RESTART_S", 0)
    manager = FeedManager()
    await manager.start(["BTCUSDT"])
    try:
        await asyncio.sleep(0.05)
        assert manager.latest("BTCUSDT").mid == 100
        assert "stopped unexpectedly" in caplog.text
    finally:
        await manager.stop()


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
