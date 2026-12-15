"""Finite-horizon first events. Index zero stores trials still waiting at the horizon."""

from dataclasses import dataclass
from math import sqrt


@dataclass(frozen=True)
class EventCurve:
    counts: tuple[int, ...]

    def __post_init__(self):
        if len(self.counts) < 2 or min(self.counts) < 0 or not sum(self.counts):
            raise ValueError("Expected a non-empty histogram and at least one turn")

    @property
    def horizon(self) -> int:
        return len(self.counts) - 1

    def by(self, turn: int) -> float:
        if not 1 <= turn <= self.horizon:
            raise ValueError("Turn outside the observation window")
        return sum(self.counts[1 : turn + 1]) / sum(self.counts)

    def interval(self, turn: int) -> tuple[float, float]:
        """95% Wilson score interval for Monte Carlo sampling error only."""
        z = 1.959963984540054
        p = self.by(turn)
        n = sum(self.counts)
        center = p + z * z / (2 * n)
        half = z * sqrt((p * (1 - p) + z * z / (4 * n)) / n)
        scale = 1 + z * z / n
        return (
            0.0 if p == 0 else (center - half) / scale,
            1.0 if p == 1 else (center + half) / scale,
        )

    @property
    def waiting_turns(self) -> float:
        """Mean completed turns still waiting, E[min(T-1, horizon)]."""
        observed = sum((t - 1) * count for t, count in enumerate(self.counts[1:], 1))
        return (observed + self.horizon * self.counts[0]) / sum(self.counts)

    @property
    def median(self) -> int | None:
        return next((t for t in range(1, self.horizon + 1) if self.by(t) >= 0.5), None)
