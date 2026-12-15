"""Experimental four-player combat pressure test. Never used as a power rating."""

from dataclasses import dataclass
from itertools import permutations

import numpy as np

from .base import Deck
from .sequencing import Pilot


@dataclass(frozen=True)
class TableResult:
    winner: int | None
    rounds: int
    removals: int
    wipes: int
    saves: int
    recasts: int
    damage: tuple[int, ...]


def table(decks: tuple[Deck, ...], power: dict[str, int], seed: int, order=(0, 1, 2, 3), rounds=16):
    if len(decks) != 4 or sorted(order) != list(range(4)) or rounds < 1:
        raise ValueError("Four decks, a seating permutation and positive rounds required")
    # Random streams follow decks, not seats.
    players = [
        Pilot(deck, np.random.default_rng(s))
        for deck, s in zip(decks, np.random.SeedSequence(seed).spawn(4), strict=True)
    ]
    removals = wipes = 0
    damage = [0] * 4

    def strength(cards):
        return sum(max(0, power.get(c.name, 0)) for c in cards if c.creature)

    def alive():
        return [i for i in order if players[i].life > 0]

    for turn in range(1, rounds + 1):
        for seat, i in enumerate(order):
            actor = players[i]
            if actor.life <= 0:
                continue
            if len(alive()) <= 1:
                break
            actor.turn(turn)
            if actor.life <= 0:
                continue
            rivals = [
                players[j] for j in (*order[seat + 1 :], *order[:seat]) if players[j].life > 0
            ]
            threat = max(rivals, key=lambda p: strength(p.board))
            if strength(threat.board) >= strength(actor.board) + 8 and actor.interact("wipe"):
                wipes += 1
                for p in [actor, *rivals]:
                    # Hexproof cannot protect the board from a global wipe.
                    if p.disrupt(wipe=True):
                        p.ready = []
            elif strength(threat.board) >= 4 and actor.interact("removal"):
                removals += 1
                threat.disrupt()

            # Unblocked pressure proxy: only old, non-mana creatures attack.
            attackers = [c for c in actor.ready if c in actor.board and not c.ramp]
            attack = strength(attackers)
            if not attack:
                continue
            target = min(rivals, key=lambda p: p.life + strength(p.board) // 2)
            hit = max(0, attack - strength(target.board) // 2)
            damage[i] += min(hit, target.life)
            target.life -= hit
        if len(alive()) <= 1:
            break
    live = alive()
    return TableResult(
        live[0] if len(live) == 1 else None,
        turn,
        removals,
        wipes,
        sum(p.saved for p in players),
        sum(max(0, n - 1) for p in players for n in p.casts.values()),
        tuple(damage),
    )


def balanced(decks, power, seeds, rounds=16):
    for seed in seeds:
        for order in permutations(range(4)):
            yield table(decks, power, seed, order, rounds)
