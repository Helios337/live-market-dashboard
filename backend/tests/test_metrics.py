from app.services.metrics import MetricsCalc


def test_latency_avg_basic():
    m = MetricsCalc()
    for v in [1.0, 2.0, 3.0]:
        m.record_latency(v)
    assert abs(m.latency_avg() - 2.0) < 1e-9


def test_latency_p95():
    m = MetricsCalc()
    for v in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]:
        m.record_latency(v)
    # 95th percentile of 1..20 -> index 19 -> 20
    assert m.latency_p95() == 20


def test_volume_window_sums_recent():
    m = MetricsCalc()
    base = 1_000_000_000_000
    for i in range(5):
        m.record_volume(base + i * 1000, 2.0)
    assert abs(m.volume(base + 4000) - 10.0) < 1e-9


def test_volume_window_expires_old():
    m = MetricsCalc(volume_seconds=1.0)
    m.record_volume(1_000_000, 5.0)      # far in the past
    m.record_volume(2_000_000, 3.0)      # recent
    assert abs(m.volume(2_000_000) - 3.0) < 1e-9


def test_volume_window_empties_without_new_trades():
    m = MetricsCalc(volume_seconds=10.0)
    m.record_volume(50_000, 5.0)
    assert m.volume(60_000) == 5.0
    assert m.volume(60_001) == 0.0


def test_empty_metrics_none():
    m = MetricsCalc()
    assert m.latency_avg() is None
    assert m.latency_p95() is None
    assert m.volume(0) == 0.0


def test_latency_window_capped():
    m = MetricsCalc(max_samples=5)
    for i in range(100):
        m.record_latency(float(i))
    assert len(m.latency_window) == 5
