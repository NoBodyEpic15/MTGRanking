from dataclasses import replace

import numpy as np

from app.simulator import Card, Config, Deck
from app.simulator.sequencing import Pilot, SequencedSimulator, Stress, pay

FOREST = Card("Forest", 0, land=True, source="G")
COMMANDER = Card("Leader", 2, pips=("G", "G"), creature=True)
DECK = Deck((COMMANDER,), (FOREST,) * 99)


def test_pips_and_tax():
    assert pay(["GU", "G"], Card("spell", 2, pips=("G", "U"))) == []
    assert pay(["GU", "C"], Card("spell", 2, pips=("G", "U"))) is None
    assert pay(["G", "G", "G"], COMMANDER, 2) is None
    assert pay(["G", "G", "G", "G"], COMMANDER, 2) == []
    assert pay(["G"], Card("spell", 1, pips=("UG",))) == []
    assert pay(["G"], Card("spell", 1, pips=("C",))) is None


def test_recast_and_wrong_colors():
    p = Pilot(DECK, np.random.default_rng(42))
    for t in range(1, 7):
        p.turn(t)
        if t in (2, 4):
            assert p.disrupt()
    assert p.casts["Leader"] == 3 and p.recast == 4
    bad = replace(DECK, library=(replace(FOREST, source="R"),) * 99)
    report = SequencedSimulator(Stress(remove=(3,))).simulate(bad, Config(8))
    assert report.commander_cast_rate == 0
    assert SequencedSimulator().simulate(DECK, Config(8)).avg_commander_cast_turn == 2


def test_draw_and_search_remove_cards_and_respect_top():
    p = Pilot(DECK, np.random.default_rng(41))
    p.hand = [Card("Draw", 1, draw=2), FOREST]
    p.turn(1)
    assert p.drawn == 2 and len(p.lib) == 89
    target = Card("Target", 7, payoff=True)
    p.lib.append(target)
    p.sources = ["G"] * 4
    p.fetch("top")
    assert p.lib[-1] == target and target not in p.hand
    p.fetch("hand")
    assert target in p.hand and target not in p.lib
