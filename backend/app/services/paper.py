from dataclasses import dataclass, field


@dataclass
class PaperAccount:
    """Simulated position that fills against the live trade stream.
    Pure, deterministic math so it is unit-testable without IO."""

    position: float = 0.0
    avg_entry: float = 0.0
    realized_pnl: float = 0.0

    def apply_fill(self, price: float, qty: float, side: str) -> None:
        """side 'buy' adds qty, 'sell' removes qty. Updates avg entry and
        books realized PnL on reductions."""
        if side == "buy":
            new_pos = self.position + qty
            if self.position >= 0:
                # increasing or flipping long: weighted avg entry
                self.avg_entry = (
                    (self.avg_entry * self.position) + (price * qty)
                ) / new_pos if new_pos != 0 else price
            else:
                # reducing a short: realize pnl = (entry - price) * qty
                self.realized_pnl += (self.avg_entry - price) * min(qty, -self.position)
            self.position = new_pos
        else:  # sell
            new_pos = self.position - qty
            if self.position <= 0:
                self.avg_entry = (
                    (self.avg_entry * (-self.position)) + (price * qty)
                ) / (-new_pos) if new_pos != 0 else price
            else:
                self.realized_pnl += (price - self.avg_entry) * min(qty, self.position)
            self.position = new_pos
        if abs(self.position) < 1e-9:
            self.position = 0.0
            self.avg_entry = 0.0

    def unrealized(self, mark: float) -> float:
        return (mark - self.avg_entry) * self.position if self.position != 0 else 0.0
