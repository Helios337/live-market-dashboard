import asyncio

from app.db import repository
from app.feed.manager import FeedManager
from app.schemas import Trade
from app.services.writer import BatchWriter


async def test_rows_survive_an_outage_in_order():
    stored, down = [], True

    async def write(rows):
        if down:
            raise ConnectionError("database is restarting")
        stored.extend(rows)

    writer = BatchWriter("test", write, max_waiting=4)
    for i in range(3):
        writer.add(i)
    await writer.flush()
    for i in range(3, 6):
        writer.add(i)
    await writer.flush()
    down = False
    await writer.flush()
    # room for four: the two oldest had to go
    assert stored == [2, 3, 4, 5]
    await writer.flush()
    assert stored == [2, 3, 4, 5]


async def test_stop_writes_what_is_left():
    stored = []

    async def write(rows):
        stored.extend(rows)

    writer = BatchWriter("test", write)
    writer.start()
    writer.add("last")
    await writer.stop()
    assert stored == ["last"]


async def test_prices_keep_coming_while_the_database_is_down(monkeypatch):
    async def fail(rows):
        raise ConnectionError("database is restarting")

    monkeypatch.setattr(repository, "save", fail)
    manager = FeedManager()
    await manager.start(["BTCUSDT"])
    try:
        await asyncio.sleep(0.5)
        before = manager.latest("BTCUSDT").ts
        await asyncio.sleep(0.5)
        assert manager.latest("BTCUSDT").ts > before
        assert manager.stale_symbols() == []
    finally:
        await manager.stop()


async def test_trades_of_the_same_millisecond_keep_their_order(app_manager):
    trades = [Trade(symbol="SAMETIME", ts=1, price=price, qty=1, side="buy") for price in (1, 2, 3, 4)]
    await repository.save(trades)
    assert [t.price for t in await repository.get_history("SAMETIME", 3)] == [2, 3, 4]
