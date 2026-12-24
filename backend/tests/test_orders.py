import asyncio

import pytest

from app.db import repository
from app.feed.manager import FeedManager
from app.schemas import BookLevel, OrderIn
from app.services.paper import fill_price

LEVELS = [BookLevel(price=100, size=1), BookLevel(price=102, size=3)]


@pytest.mark.parametrize(
    "qty, price",
    [(0.5, 100), (1, 100), (2, 101), (4, 101.5), (4.001, None)],
    ids=["part of a level", "one level", "two levels", "all there is", "more than there is"],
)
def test_fill_price_walks_the_book(qty, price):
    assert fill_price(LEVELS, qty) == price


async def order(client, side="buy", qty=0.5, symbol="btcusdt"):
    return await client.post("/api/orders", json={"symbol": symbol, "side": side, "qty": qty})


async def test_order_moves_the_position(client, app_manager):
    account = app_manager.states["BTCUSDT"].paper
    start = account.position
    r = await order(client)
    assert r.status_code == 201
    fill = r.json()
    assert (fill["symbol"], fill["side"], fill["qty"]) == ("BTCUSDT", "buy", 0.5)
    assert account.position == pytest.approx(start + 0.5)
    # the market's own trades do not move it
    await asyncio.sleep(0.3)
    assert account.position == pytest.approx(start + 0.5)
    r = await client.get("/api/orders/BTCUSDT?limit=1")
    assert r.json() == [fill]


async def test_buying_costs_more_than_selling_brings(client):
    bought, sold = (await order(client)).json(), (await order(client, "sell")).json()
    assert bought["price"] > sold["price"]


@pytest.mark.parametrize("body", [{"qty": 0}, {"qty": -1}, {"qty": "NaN"}, {"side": "hold"}])
async def test_impossible_orders_are_refused(client, body):
    assert (await order(client, **body)).status_code == 422


async def test_unknown_symbol(client):
    assert (await order(client, symbol="NOPE")).status_code == 404


async def test_order_larger_than_the_book(client):
    r = await order(client, qty=1_000_000)
    assert r.status_code == 409
    assert "smaller amount" in r.json()["detail"]


async def test_no_order_at_an_old_price(client, app_manager):
    state = app_manager.states["BTCUSDT"]
    state._task.cancel()
    state.book = state.book.model_copy(update={"ts": state.book.ts - 60_000})
    r = await order(client)
    assert r.status_code == 409
    assert "no live price" in r.json()["detail"]


async def test_order_that_cannot_be_stored_is_not_placed(client, app_manager, monkeypatch):
    async def fail(order):
        raise ConnectionError("database is restarting")

    monkeypatch.setattr(repository, "save_order", fail)
    account = app_manager.states["BTCUSDT"].paper
    before = account.position
    assert (await order(client)).status_code == 409
    assert account.position == before


async def test_account_survives_a_restart():
    symbol = "RESTART"
    first = FeedManager()
    await first.start([symbol])
    await asyncio.sleep(0.05)
    for side, qty in (("buy", 0.3), ("buy", 0.2), ("sell", 0.4)):
        await first.place_order(OrderIn(symbol=symbol, side=side, qty=qty))
    await first.stop()

    second = FeedManager()
    await second.start([symbol])
    try:
        assert second.states[symbol].paper == first.states[symbol].paper
        assert second.states[symbol].paper.position == pytest.approx(0.1)
    finally:
        await second.stop()
