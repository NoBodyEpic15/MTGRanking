"""Portable value objects for role simulations."""

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from math import isfinite

from .events import EventCurve


@dataclass(frozen=True)
class Card:
    name: str
    cmc: float
    effective_cmc: float | None = None
    land: bool = False
    tapped: bool = False
    ramp: int = 0
    enabler: bool = False
    payoff: bool = False
    # Opt-in research policy fields. The vectorized baseline ignores them.
    pips: tuple[str, ...] = ()
    source: str = ""
    draw: int = 0
    tutor: str = ""
    creature: bool = False
    removal: bool = False
    wipe: bool = False
    protection: bool = False
    mana_supported: bool = True

    def __post_init__(self):
        if not self.name or self.ramp < 0:
            raise ValueError("Invalid card or ramp")
        for value in (self.cmc, self.effective_cmc):
            if value is not None and (not isfinite(value) or value < 0):
                raise ValueError("Invalid mana cost")


@dataclass(frozen=True)
class Deck:
    commanders: tuple[Card, ...]
    library: tuple[Card, ...]

    def __post_init__(self):
        if len(self.commanders) not in (1, 2) or len(self.library) + len(self.commanders) != 100:
            raise ValueError("Expected 100 cards including one or two commanders")


@dataclass(frozen=True)
class Config:
    iterations: int = 1000
    seed: int = 42
    turns: int = 10

    def __post_init__(self):
        if self.iterations < 1 or self.seed < 0 or not 5 <= self.turns <= 30:
            raise ValueError("Use positive iterations, nonnegative seed and 5–30 turns")


@dataclass(frozen=True)
class TurnPoint:
    turn: int
    avg_mana: float
    p25_mana: float
    p75_mana: float


@dataclass(frozen=True)
class SimulationReport:
    iterations: int
    mana_by_turn: tuple[TurnPoint, ...]
    keepable_hand_rate: float
    mana_screw_rate: float
    mana_flood_rate: float
    commander_cast_rate: float
    lens_payoff_rate: float
    avg_commander_cast_turn: float | None
    avg_lens_payoff_turn: float | None

    commander_curve: EventCurve | None = None
    payoff_curve: EventCurve | None = None

    def metrics(self) -> dict:
        return {
            "iterations": self.iterations,
            **{f"avg_mana_t{p.turn}": p.avg_mana for p in self.mana_by_turn[1:5]},
            "avg_commander_cast_turn": self.avg_commander_cast_turn,
            "avg_lens_payoff_turn": self.avg_lens_payoff_turn,
            "keepable_hand_rate": self.keepable_hand_rate,
            "mana_screw_rate": self.mana_screw_rate,
            "mana_flood_rate": self.mana_flood_rate,
            "avg_combo_assembly_turn": None,
            "color_hit_rate_t3": None,
        }

    def payload(self) -> dict:
        return {**self.metrics(), "mana_by_turn": [asdict(p) for p in self.mana_by_turn]}


DEFAULT_CONFIG = Config()


class BaseSimulator(ABC):
    @abstractmethod
    def simulate(self, deck: Deck, config: Config = DEFAULT_CONFIG) -> SimulationReport:
        """Return aggregate metrics for independent seeded trials."""
