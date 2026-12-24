from app.feed.simulated import SimulatedFeed
from app.schemas import OrderBook, Trade
import asyncio


START_PRICE = 1966.1868


async def collect(symbol, n_trades=5, n_books=3):
    feed = SimulatedFeed(symbol, seed=42)
    trades = []
    books = []

    async def on_trade(t: Trade):
        trades.append(t)

    async def on_book(b: OrderBook):
        books.append(b)

    # run the feed manually for a short, bounded time
    task = asyncio.create_task(feed.run(on_trade, on_book))
    await asyncio.sleep(0.5)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    return trades, books


def test_simulated_emits_trades_and_books():
    trades, books = asyncio.run(collect("BTCUSDT"))
    assert len(trades) > 0
    assert len(books) > 0


def test_book_has_20_levels_each_side():
    _, books = asyncio.run(collect("BTCUSDT"))
    b = books[0]
    assert len(b.bids) == 20
    assert len(b.asks) == 20


def test_book_monotonic_descending_bids():
    _, books = asyncio.run(collect("BTCUSDT"))
    b = books[0]
    prices = [lv.price for lv in b.bids]
    assert prices == sorted(prices, reverse=True)


def test_book_asks_above_bids():
    _, books = asyncio.run(collect("BTCUSDT"))
    b = books[0]
    assert b.best_ask > b.best_bid
    assert b.spread > 0


def test_trade_fields_valid():
    trades, _ = asyncio.run(collect("BTCUSDT"))
    t = trades[0]
    assert t.symbol == "BTCUSDT"
    assert t.price > 0
    assert t.qty > 0
    assert t.side in ("buy", "sell")


def test_simulation_is_the_same_in_every_run():
    # A fixed value, because hash() differs between processes, not within one.
    assert round(SimulatedFeed("BTCUSDT").mid, 4) == START_PRICE


def test_simulated_is_deterministic_with_seed():
    t1, _ = asyncio.run(collect("ETHUSDT"))
    t2, _ = asyncio.run(collect("ETHUSDT"))
    assert t1[0].price == t2[0].price
