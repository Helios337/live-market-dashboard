from dataclasses import dataclass

from app.schemas import BookLevel


def fill_price(levels: list[BookLevel], qty: float) -> float | None:
    """Average price of a market order that takes `qty` from these levels,
    best price first. None when they hold less than that."""
    left, cost = qty, 0.0
    for level in levels:
        taken = min(left, level.size)
        cost += taken * level.price
        left -= taken
        if left <= 1e-9:
            return cost / qty
    return None


@dataclass
class PaperAccount:
    """Position built from the paper orders placed for one symbol.
    Pure, deterministic math so it is unit-testable without IO."""

    position: float = 0.0
    avg_entry: float = 0.0
    realized_pnl: float = 0.0

    def apply_fill(self, price: float, qty: float, side: str) -> None:
        """side 'buy' adds qty, 'sell' removes qty. Updates avg entry and
        books realized PnL on reductions. When a fill flips the position
        (short -> long or long -> short), the closed portion is realized and
        the remaining position re-bases its entry to the fill price."""
        if side == "buy":
            new_pos = self.position + qty
            if self.position >= 0:
                # increasing (or opening) a long: weighted avg entry
                self.avg_entry = (
                    (self.avg_entry * self.position) + (price * qty)
                ) / new_pos if new_pos != 0 else price
            else:
                # reducing a short: realize pnl on the closed portion
                closed = min(qty, -self.position)
                self.realized_pnl += (self.avg_entry - price) * closed
                if qty > -self.position:
                    # flip to long: remaining contracts enter at this price
                    self.avg_entry = price
            self.position = new_pos
        else:  # sell
            new_pos = self.position - qty
            if self.position <= 0:
                self.avg_entry = (
                    (self.avg_entry * (-self.position)) + (price * qty)
                ) / (-new_pos) if new_pos != 0 else price
            else:
                # reducing a long: realize pnl on the closed portion
                closed = min(qty, self.position)
                self.realized_pnl += (price - self.avg_entry) * closed
                if qty > self.position:
                    # flip to short: remaining contracts enter at this price
                    self.avg_entry = price
            self.position = new_pos
        if abs(self.position) < 1e-9:
            self.position = 0.0
            self.avg_entry = 0.0

    def unrealized(self, mark: float) -> float:
        return (mark - self.avg_entry) * self.position if self.position != 0 else 0.0
