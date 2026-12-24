import time
from collections import deque
from dataclasses import dataclass, field

import asyncio


@dataclass
class MetricsCalc:
    """Rolling trade-latency and volume window. Pure math, unit-testable."""

    latency_window: deque = field(default_factory=deque)
    volume_window: deque = field(default_factory=deque)
    max_samples: int = 200
    volume_seconds: float = 10.0

    def record_latency(self, ms: float) -> None:
        self.latency_window.append(ms)
        if len(self.latency_window) > self.max_samples:
            self.latency_window.popleft()

    def record_volume(self, ts: int, qty: float) -> None:
        self.volume_window.append((ts, qty))
        self._expire(ts)

    def _expire(self, now: int) -> None:
        cutoff = now - self.volume_seconds * 1000.0
        while self.volume_window and self.volume_window[0][0] < cutoff:
            self.volume_window.popleft()

    def latency_avg(self) -> float | None:
        if not self.latency_window:
            return None
        return sum(self.latency_window) / len(self.latency_window)

    def latency_p95(self) -> float | None:
        if not self.latency_window:
            return None
        s = sorted(self.latency_window)
        idx = min(len(s) - 1, int(0.95 * len(s)))
        return s[idx]

    def volume(self, now: int) -> float:
        """Needs the time: without new trades the window still moves on."""
        self._expire(now)
        return sum(q for _, q in self.volume_window)
