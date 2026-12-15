"""Experimental reference policy. Slower than the dashboard's vectorized baseline."""

from dataclasses import dataclass
from math import ceil

import numpy as np

from .base import Card, Deck
from .goldfish import GoldfishSimulator


def pay(pool: list[str], card: Card, extra: int = 0) -> list[str] | None:
    """Match pips to distinct sources via augmenting paths, then pay generic costs."""
    total = max(ceil(card.cmc), len(card.pips)) + extra
    if len(pool) < total or not card.mana_supported:
        return None
    used = match_sources(pool, card.pips)
    if used is None:
        return None
    left = [source for j, source in enumerate(pool) if j not in used]
    return left[total - len(card.pips) :]


def match_sources(pool: list[str], pips: tuple[str, ...]) -> dict[int, int] | None:
    """Map each consumed source index to the pip it satisfies."""
    used = {}

    def match(i, visited):
        for j, source in enumerate(pool):
            if j in visited or not any(color in source for color in pips[i]):
                continue
            visited.add(j)
            if j not in used or match(used[j], visited):
                used[j] = i
                return True
        return False

    for i in range(len(pips)):
        if not match(i, set()):
            return None
    return used


@dataclass(frozen=True)
class Stress:
    remove: tuple[int, ...] = ()
    wipes: tuple[int, ...] = ()


class Pilot:
    def __init__(self, deck: Deck, rng):
        self.rng = rng
        self.commanders = deck.commanders
        self.casts = {c.name: 0 for c in deck.commanders}
        self.board = []
        self.sources = []
        self.life = 40
        self.ready = []
        self.first = self.payoff = self.recast = 0
        self.drawn = self.tutored = self.saved = 0

        self.pool = []
        for attempt in range(2):
            self.lib = [deck.library[i] for i in rng.permutation(len(deck.library))]
            self.hand = self.lib[-7:]
            del self.lib[-7:]
            if not attempt:
                self.keep = 2 <= sum(c.land for c in self.hand) <= 4
                if self.keep:
                    break
        self.lands_seen = sum(c.land for c in self.hand)

    def draw(self, n=1):
        for _ in range(n):
            if not self.lib:
                self.life = 0
                return
            card = self.lib.pop()
            self.lands_seen += card.land
            self.hand.append(card)

    def interact(self, attr):
        for i, c in enumerate(self.hand):
            if getattr(c, attr):
                rest = pay(self.pool, c)
                if rest is not None:
                    self.pool = rest
                    self.hand.pop(i)
                    return True
        return False

    def disrupt(self, wipe=False):
        if not self.board:
            return False
        if not wipe and self.interact("protection"):
            self.saved += 1
            return False
        if wipe:
            self.board.clear()
        else:
            c = max(self.board, key=lambda x: (x in self.commanders, x.payoff, x.cmc))
            self.board.remove(c)
        return True

    def fetch(self, where):
        if not self.lib:
            return
        need_land = len(self.sources) < 4 and not any(c.land for c in self.hand)

        def value(c):
            return (c.land if need_land else c.payoff, c.ramp, c.draw, -c.cmc)

        index = max(range(len(self.lib)), key=lambda i: value(self.lib[i]))
        card = self.lib.pop(index)
        self.rng.shuffle(self.lib)
        self.tutored += 1
        if where == "top":
            self.lib.append(card)
        else:
            self.hand.append(card)
            self.lands_seen += card.land

    def priority(self, c, t):
        return (
            9
            if c.payoff
            else 8
            if c.ramp and t <= 5
            else 7
            if c.tutor
            else 6
            if c.draw
            else 5
            if c.enabler
            else 4
            if c.creature
            else 3
            if c.ramp
            else 0
        )

    def payment(self, card, pool):
        tax = 2 * self.casts[card.name] if card in self.commanders else 0
        return pay(pool, card, tax)

    def choose(self, ranked):
        for _, _, card in ranked:
            rest = self.payment(card, self.pool)
            if rest is not None:
                return card, rest
        return None

    def before_resolve(self, card, turn):
        """Optional research hook after payment, before this spell enters the board."""

    def land_tapped(self, card):
        return card.tapped

    def choose_land(self, t):
        missing = set("".join(p for c in self.commanders for p in c.pips))
        for source in self.pool:
            if len(source) == 1:
                missing.discard(source)
        return max(
            (c for c in self.hand if c.land),
            key=lambda c: (
                len(missing.intersection(c.source)),
                not self.land_tapped(c),
                len(c.source),
            ),
            default=None,
        )

    def after_land(self, land, t):
        """Optional research hook for an actual land play."""

    def cast(self, choice, t):
        card, self.pool = choice
        boss = card in self.commanders
        if boss:
            self.first = self.first or t
            if self.casts[card.name]:
                self.recast = self.recast or t
            self.casts[card.name] += 1
        else:
            self.hand.remove(card)
        self.before_resolve(card, t)
        if card.creature or boss:
            self.board.append(card)
        elif card.ramp:
            self.sources.extend([card.source or "C"] * card.ramp)
        if card.payoff:
            self.payoff = self.payoff or t
        if card.draw:
            self.draw(card.draw)
            self.drawn += card.draw
        if card.tutor:
            self.fetch(card.tutor)

    def turn(self, t):
        self.ready = self.board.copy()
        self.draw()
        self.pool = self.sources.copy()
        for c in self.board:
            self.pool.extend([c.source or "C"] * c.ramp)
        land = self.choose_land(t)
        if land:
            tapped = self.land_tapped(land)
            self.hand.remove(land)
            self.sources.append(land.source or "?")
            if not tapped:
                self.pool.append(self.sources[-1])
            self.after_land(land, t)
        self.pool.sort(key=len)
        mana = len(self.pool)
        while self.life > 0:
            candidates = []
            for c in self.commanders:
                if c not in self.board and self.casts[c.name] * 2 + c.cmc <= len(self.pool):
                    candidates.append((10, -c.cmc, c))
            for c in self.hand:
                if c.land or c.cmc > len(self.pool):
                    continue
                priority = self.priority(c, t)
                if priority:
                    candidates.append((priority, -c.cmc, c))
            choice = self.choose(sorted(candidates, key=lambda x: x[:2], reverse=True))
            if choice is None:
                break
            self.cast(choice, t)
        return mana


class SequencedSimulator(GoldfishSimulator):
    """Same report contract, explicit color matching and optional scripted disruptions."""

    def __init__(self, stress=None):
        self.stress = stress or Stress()

    def _batch(self, deck, turns, n, rng):
        mana = np.zeros((turns, n), dtype=int)
        stats = np.zeros((4, n), dtype=int)
        for i, seed in enumerate(rng.integers(0, 2**63 - 1, n)):
            p = Pilot(deck, np.random.default_rng(seed))
            for t in range(1, turns + 1):
                mana[t - 1, i] = p.turn(t)
                if t == 5:
                    stats[1, i] = p.lands_seen
                if t in self.stress.remove:
                    p.disrupt()
                if t in self.stress.wipes:
                    p.disrupt(True)
            stats[0, i], stats[2, i], stats[3, i] = p.keep, p.first, p.payoff
        return mana, *stats
