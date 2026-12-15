import json
from math import comb

import pytest

from app.analyzer.models import SimulationMetricsInput
from app.api.analyze import SimulationReportPayload
from app.simulator import BaseSimulator, Card, Config, Deck, GoldfishSimulator
from benchmarks.calibrate import ROOT, differences, run

LAND = Card("Basic", 0, land=True)
BLANK = Card("Other", 2)
CMD = Card("Commander", 4)


SMALL = Config(256)


def simulate(library, config=SMALL):
    return GoldfishSimulator().simulate(Deck((CMD,), library), config)


def test_portable_and_repeatable_across_batches():
    engine = GoldfishSimulator()
    assert isinstance(engine, BaseSimulator)
    deck = Deck((CMD,), (LAND,) * 36 + (BLANK,) * 63)
    a = engine.simulate(deck, Config(4097, 7))
    assert a == engine.simulate(deck, Config(4097, 7))
    assert a != engine.simulate(deck, Config(4097, 8))
    assert SimulationMetricsInput(**a.metrics()).model_dump() == a.metrics()
    assert SimulationReportPayload(**a.payload()).model_dump() == a.payload()
    assert all(p.p25_mana <= p.p75_mana for p in a.mana_by_turn)


def test_no_mana_no_fake_turn():
    report = simulate((BLANK,) * 99)
    assert report.commander_cast_rate == report.lens_payoff_rate == 0
    assert report.avg_commander_cast_turn is report.avg_lens_payoff_turn is None
    assert report.mana_screw_rate == 1


@pytest.mark.parametrize("tapped", [False, True])
def test_one_land_per_turn(tapped):
    report = simulate((Card("Land", 0, land=True, tapped=tapped),) * 99)
    assert [p.avg_mana for p in report.mana_by_turn] == list(range(1 - tapped, 11 - tapped))
    assert report.avg_commander_cast_turn == 4 + tapped
    assert report.mana_flood_rate == 1


def test_free_redraw_against_exact_hypergeometric_probability():
    report = simulate((LAND,) * 36 + (BLANK,) * 63, Config(20000, 123))
    p = [comb(36, k) * comb(63, 7 - k) / comb(99, 7) for k in range(8)]
    keep = sum(p[2:5])
    # A kept first hand always has a land. After a redraw, eight cards are seen by T1.
    hit = 1 - (1 - keep) * comb(63, 8) / comb(99, 8)
    assert report.keepable_hand_rate == pytest.approx(keep, abs=0.015)
    assert report.mana_by_turn[0].avg_mana == pytest.approx(hit, abs=0.005)


def test_no_replay_of_zero_cost_ramp():
    report = simulate((Card("Ramp", 0, ramp=1),) * 99)
    assert [p.avg_mana for p in report.mana_by_turn[:4]] == [0, 8, 9, 10]


def test_payoff_discount_requires_support():
    target = Card("Target", 20, 0, payoff=True)
    lib = (LAND,) * 40 + (target,) * 30
    without = simulate(lib + (BLANK,) * 29)
    supported = simulate(lib + (Card("Setup", 0, enabler=True),) * 29)
    assert without.lens_payoff_rate == 0
    assert supported.lens_payoff_rate > 0.9
    assert supported.avg_lens_payoff_turn >= 4


def test_partners():
    report = GoldfishSimulator().simulate(Deck((CMD, Card("Partner", 2)), (LAND,) * 98))
    assert report.avg_commander_cast_turn == 2


def test_invalid_decks_and_config():
    with pytest.raises(ValueError):
        Deck((CMD,), (LAND,) * 98)
    with pytest.raises(ValueError):
        Config(0)
    with pytest.raises(ValueError):
        Config(turns=4)
    with pytest.raises(ValueError):
        Card("Invalid", float("nan"))


def test_offline_calibration():
    expected = json.loads((ROOT / "golden.json").read_text())
    paths = {p.stem: p for p in (ROOT / "decks").glob("*.txt")}
    assert paths.keys() == expected.keys() and 15 <= len(paths) <= 25
    results = {name: run(path, Config()) for name, path in paths.items()}
    for name, row in results.items():
        assert not list(differences(name, row, expected[name]))
    for family in ("precon_simic", "jace_polymorph", "cedh_blue_farm"):
        base = results[family + "_base"]
        assert base["avg_mana_t3"] > results[family + "_less_ramp"]["avg_mana_t3"]
        assert results[family + "_more_land"]["mana_screw_rate"] < base["mana_screw_rate"]
