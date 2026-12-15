import csv
from collections import Counter

import numpy as np
import pytest

from app.simulator import Card, Deck
from app.simulator.sequencing import Pilot
from app.simulator.table import balanced, table
from benchmarks.calibrate import ROOT

CMD = Card("Threat", 1, creature=True)
DECK = Deck((CMD,), (Card("Basic", 0, land=True, source="U"),) * 99)


def test_seats_and_no_free_first_turn_attack():
    decks = (DECK,) * 4
    power = {"Threat": 100}
    assert table(decks, power, 1, rounds=1).damage == (0, 0, 0, 0)
    results = list(balanced(decks, power, [1]))
    assert len(results) == 24
    assert Counter(r.winner for r in results) == {0: 6, 1: 6, 2: 6, 3: 6}
    with pytest.raises(ValueError):
        table(decks, power, 1, (0, 1, 2, 2))


def test_targeting_vs_global():
    p = Pilot(DECK, np.random.default_rng(42))
    p.turn(1)
    p.pool = ["U"]
    p.hand = [Card("Protect", 1, protection=True)] * 2
    assert not p.disrupt()
    assert p.saved == 1 and p.pool == []
    p.pool = ["U"]
    assert p.disrupt(wipe=True)
    assert not p.board and len(p.hand) == 1


def test_audit_has_minimum_breadth_and_explicit_exclusions():
    with (ROOT / "reference_audit.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    valid = [r for r in rows if r["status"] == "ok"]
    assert len({(r["code"], r["name"]) for r in valid}) >= 100
    for row in rows:
        if row["status"] != "ok":
            assert not row["power"]
        else:
            assert 0 <= float(row["sequenced_t4"]) <= float(row["sequenced_end"]) <= 1
