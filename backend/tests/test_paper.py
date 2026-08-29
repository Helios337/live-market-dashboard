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


def test_flip_short_to_long_rebases_entry():
    # short 5 @ 100, then buy 7 @ 80: realize +20 * 5 on the closed part,
    # and the remaining 2-long must re-base to entry 80 (not keep 100).
    p = PaperAccount()
    p.apply_fill(100.0, 5.0, "sell")
    p.apply_fill(80.0, 7.0, "buy")
    assert p.position == 2.0
    assert abs(p.realized_pnl - 100.0) < 1e-9
    assert abs(p.avg_entry - 80.0) < 1e-9
    # further gain must be measured vs the new basis: mark 90 -> +10 * 2 = +20
    assert abs(p.unrealized(90.0) - 20.0) < 1e-9


def test_flip_long_to_short_rebases_entry():
    # long 5 @ 100, then sell 7 @ 120: realize +20 * 5 on the closed part,
    # and the remaining 2-short must re-base to entry 120 (not keep 100).
    p = PaperAccount()
    p.apply_fill(100.0, 5.0, "buy")
    p.apply_fill(120.0, 7.0, "sell")
    assert p.position == -2.0
    assert abs(p.realized_pnl - 100.0) < 1e-9
    assert abs(p.avg_entry - 120.0) < 1e-9
    # mark 110 vs short basis 120 -> +10 * 2 = +20
    assert abs(p.unrealized(110.0) - 20.0) < 1e-9
