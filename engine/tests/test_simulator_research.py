"""Protect first-event semantics and the matched offline research design."""

from dataclasses import replace

import pytest

from app.simulator import Config, GoldfishSimulator
from app.simulator.events import EventCurve
from benchmarks.calibrate import ROOT, run
from benchmarks.research import load, paired, study


def test_identical_conditional_times_can_hide_different_decks():
    scarce = EventCurve((90, 0, 10, 0, 0))
    routine = EventCurve((0, 0, 100, 0, 0))
    assert scarce.median is None
    assert routine.median == 2
    assert scarce.by(2) == 0.1
    assert scarce.waiting_turns == 3.7
    assert routine.waiting_turns == 1
    assert scarce.interval(1)[0] == 0
    assert routine.interval(4)[1] == 1
    assert scarce.interval(2) == pytest.approx((0.05523, 0.17437), abs=0.00001)


def test_invalid_histograms_and_horizons():
    for counts in [(), (2,), (-1, 5), (0, 0)]:
        with pytest.raises(ValueError):
            EventCurve(counts)
    with pytest.raises(ValueError):
        EventCurve((1, 1)).by(2)


def test_stable_prefix_under_longer_horizon():
    deck = load("jace_polymorph_base")[2]
    sim = GoldfishSimulator()
    a = sim.simulate(deck, Config(4097, 13, 6))
    b = sim.simulate(deck, Config(4097, 13, 14))
    assert a.payoff_curve.by(6) == b.payoff_curve.by(6) == a.lens_payoff_rate
    assert a.commander_curve.by(6) == b.commander_curve.by(6)
    assert a.mana_by_turn == b.mana_by_turn[:6]
    assert b.payoff_curve.by(14) >= b.payoff_curve.by(6)


def test_paired_card_order_control():
    deck = load("jace_polymorph_base")[2]
    reverse = replace(deck, library=deck.library[::-1])
    changes = paired(deck, reverse, Config(256, 12))
    assert all(v["approx95"] == [0, 0] for v in changes.values())


def test_study_exercises_real_analyzer_and_filters_missing_roles():
    config = Config(256, 11)
    rows = study(config)["decks"]
    key = "cedh_blue_farm_base"
    reference = run(ROOT / "decks" / (key + ".txt"), config)
    assert rows[key]["sim"]["power"] == reference["power"]
    assert rows[key]["pair_present"] and rows["retain_line"]["pair_present"]
    assert not rows["break_line"]["pair_present"]
    assert "payoff_rate" not in rows[key]
    assert "payoff_rate" in rows["jace_polymorph_base"]
    assert rows[key]["largest_step"][1][0] - rows[key]["largest_step"][0][0] == pytest.approx(0.01)
