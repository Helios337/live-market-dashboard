from app.services.paper import PaperAccount


def test_buy_builds_long_position():
    p = PaperAccount()
    p.apply_fill(100.0, 1.0, "buy")
    assert p.position == 1.0
    assert p.avg_entry == 100.0


def test_realized_pnl_on_sell():
    p = PaperAccount()
    p.apply_fill(100.0, 1.0, "buy")
    p.apply_fill(120.0, 1.0, "sell")  # sold for +20
    assert p.position == 0.0
    assert abs(p.realized_pnl - 20.0) < 1e-9


def test_avg_entry_weighted():
    p = PaperAccount()
    p.apply_fill(100.0, 1.0, "buy")
    p.apply_fill(200.0, 1.0, "buy")
    assert abs(p.avg_entry - 150.0) < 1e-9
    assert p.position == 2.0


def test_unrealized_pnl():
    p = PaperAccount()
    p.apply_fill(100.0, 2.0, "buy")
    assert abs(p.unrealized(110.0) - 20.0) < 1e-9


def test_short_realized_pnl():
    p = PaperAccount()
    p.apply_fill(100.0, 1.0, "sell")  # short 1 @ 100
    p.apply_fill(80.0, 1.0, "buy")   # cover @ 80 -> +20
    assert p.position == 0.0
    assert abs(p.realized_pnl - 20.0) < 1e-9


def test_position_flattens_clears_entry():
    p = PaperAccount()
    p.apply_fill(100.0, 1.0, "buy")
    p.apply_fill(100.0, 1.0, "sell")
    assert p.position == 0.0
    assert p.avg_entry == 0.0
