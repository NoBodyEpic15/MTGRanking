"""Vectorized, bounded-memory goldfish. Each row represents one independent hand."""

import math

import numpy as np

from .base import DEFAULT_CONFIG, BaseSimulator, Config, Deck, SimulationReport, TurnPoint
from .events import EventCurve


class GoldfishSimulator(BaseSimulator):
    def simulate(self, deck: Deck, config: Config = DEFAULT_CONFIG) -> SimulationReport:
        rng = np.random.default_rng(config.seed)
        n = config.iterations
        turns = config.turns
        # Aggregate integer histograms instead of retaining all trajectories.
        hist = [np.zeros(1, dtype=int) for _ in range(turns)]
        kept = screw = flood = 0
        events = np.zeros((2, turns + 1), dtype=int)
        for start in range(0, n, 4096):
            size = min(n - start, 4096)
            mana, keep, lands, commander, payoff = self._batch(deck, turns, size, rng)
            kept += int(keep.sum())
            screw += int((lands < 3).sum())
            flood += int((lands >= 7).sum())
            for i, times in enumerate((commander, payoff)):
                events[i] += np.bincount(times, minlength=turns + 1)
            for i, row in enumerate(mana):
                counts = np.bincount(row)
                if counts.size > hist[i].size:
                    hist[i] = np.pad(hist[i], (0, counts.size - hist[i].size))
                hist[i][: counts.size] += counts

        def point(i, counts):
            quartiles = np.searchsorted(counts.cumsum(), np.ceil(n * np.array([0.25, 0.75])))
            return TurnPoint(
                i + 1,
                float(counts @ np.arange(counts.size) / n),
                float(quartiles[0]),
                float(quartiles[1]),
            )

        def average(counts):
            hits = n - counts[0]
            return float(counts @ np.arange(turns + 1) / hits) if hits else None

        return SimulationReport(
            n,
            tuple(point(i, h) for i, h in enumerate(hist)),
            kept / n,
            screw / n,
            flood / n,
            float(1 - events[0, 0] / n),
            float(1 - events[1, 0] / n),
            average(events[0]),
            average(events[1]),
            commander_curve=EventCurve(tuple(map(int, events[0]))),
            payoff_curve=EventCurve(tuple(map(int, events[1]))),
        )

    @staticmethod
    def _batch(deck, turns, n, rng):
        cards = deck.library

        def shuffle():
            return rng.permuted(np.broadcast_to(np.arange(len(cards)), (n, len(cards))), axis=1)[
                :, : 7 + turns
            ].copy()

        ids = shuffle()
        is_land = np.array([c.land for c in cards])
        opening = is_land[ids[:, :7]].sum(axis=1)
        keep = (opening >= 2) & (opening <= 4)
        # Draw a full independent second matrix for matched A/B random streams.
        ids[~keep] = shuffle()[~keep]
        land = is_land[ids]
        tapped = np.array([c.tapped for c in cards])[ids]
        raw = np.array([math.ceil(c.cmc) for c in cards])[ids]
        effective = np.array(
            [math.ceil(c.cmc if c.effective_cmc is None else c.effective_cmc) for c in cards]
        )[ids]
        ramp = np.array([c.ramp for c in cards])[ids]
        enable = np.array([c.enabler for c in cards])[ids]
        payoff = np.array([c.payoff for c in cards])[ids]
        commander_cost = min(math.ceil(c.cmc) for c in deck.commanders)
        hand = np.zeros_like(land)
        hand[:, :7] = True
        permanent = np.zeros(n, dtype=int)
        commander = np.zeros(n, dtype=int)
        hit = np.zeros(n, dtype=int)
        enabled = np.zeros(n, dtype=bool)
        curve = np.zeros((turns, n), dtype=int)
        rows = np.arange(n)

        for t in range(1, turns + 1):
            hand[:, 6 + t] = True
            available = hand & land
            index = np.argmax(available * (2 - tapped.astype(int)), axis=1)
            drop = available[rows, index]
            hand[rows[drop], index[drop]] = False
            permanent += drop
            pool = permanent - (drop & tapped[rows, index])
            curve[t - 1] = pool
            cast = (commander == 0) & (pool >= commander_cost)
            commander[cast] = t
            pool[cast] -= commander_cost
            # One card leaves each active hand per pass, including zero-cost spells.
            while True:
                ready = commander[:, None] > 0
                discount = ready & (enabled[:, None] | ~payoff)
                cost = np.where(discount, effective, raw)
                # Hard casting remains possible without a commander or an enabler.
                cost = np.minimum(cost, raw)
                priority = np.where(
                    (hit[:, None] == 0) & payoff,
                    3,
                    np.where(ramp > 0, 2, (enable & ~enabled[:, None]).astype(int)),
                )
                priority *= hand & ~land & (cost <= pool[:, None])
                idx = np.argmax(priority, axis=1)
                active = rows[priority[rows, idx] > 0]
                if not active.size:
                    break
                selection = (active, idx[active])
                hand[selection] = False
                pool[active] -= cost[selection]
                permanent[active] += ramp[selection]
                enabled[active] |= enable[selection]
                first = active[payoff[selection] & (hit[active] == 0)]
                hit[first] = t
        return curve, keep, land[:, :12].sum(axis=1), commander, hit
