"""Audit contract tests with synthetic cards, no external database needed."""

import gzip
import json

import numpy as np
import pytest

from app.simulator import Card, Deck
from app.simulator.horizon import HorizonPilot
from app.simulator.triggers import compile_rules
from benchmarks.equipment_probe import equip, parse_equipment, scenarios
from benchmarks.mechanics_audit import audit, observe

EQUIP = "Equipped creature gets +1/-1.\nWhenever equipped creature dies, draw two cards.\nEquip {1}"


def row(text):
    return {"name": "Sample", "type_line": "Creature", "oracle_text": text}


def test_mention_does_not_imply_provider_or_execution():
    _, hits, _ = observe(row("Whenever an opponent draws a card, you gain 1 life."))
    assert hits["draw"] == {"mention": True, "provider": False, "compiled": False}


def test_another_effect_is_not_evidence_for_draw():
    flags, hits, _ = observe(row("When this creature enters, you gain 1 life.\n{T}: Draw a card."))
    assert flags["compiled_effect"]
    assert hits["draw"]["provider"] and not hits["draw"]["compiled"]
    assert hits["life_gain"]["compiled"]


def test_reverse_face_does_not_count_as_front():
    assert "draw" not in observe(row("Flying\n//\nDraw two cards."))[1]


def test_real_dispatch_checks_token_entry_and_draw():
    source = Card("Listener", 1, creature=True)
    spell = Card("Maker", 2)
    rules = {
        source.name: compile_rules(
            source.name,
            "Creature",
            "Whenever another creature you control enters, draw a card.",
            extended=True,
        ),
        spell.name: compile_rules(
            spell.name, "Sorcery", "Create two 1/1 white Soldier creature tokens.", extended=True
        ),
    }
    deck = Deck((Card("Commander", 10),), (Card("Blank", 9),) * 99)
    pilot = HorizonPilot(deck, np.random.default_rng(42), rules, lookahead=True)
    pilot.board.append(source)
    before = len(pilot.hand)
    pilot.dispatch(spell, 2)
    assert pilot.tokens == 2 and pilot.drawn == 2
    assert len(pilot.hand) == before + 2


def test_equipment_reference():
    outcomes = scenarios(EQUIP)
    assert {k: v["draws"] for k, v in outcomes.items()} == {
        "one_toughness": 2,
        "two_toughness": 0,
        "anthem": 0,
        "outlet_after_anthem": 2,
        "exile_replacement": 0,
        "no_mana": 0,
    }
    assert outcomes["one_toughness"]["events"] == ["equip", "zero_toughness", "dies", "draw"]
    assert "dies" not in outcomes["exile_replacement"]["events"]


def test_equipment_cost_and_quantity_are_parsed():
    item = parse_equipment(EQUIP.replace("{1}", "{3}").replace("two", "three"))
    assert equip(item, toughness=1, mana=2)["mana_left"] == 2
    assert equip(item, toughness=1, mana=4)["draws"] == 3
    assert parse_equipment(EQUIP + "\nFlying") is None
    with pytest.raises(ValueError):
        equip(item, toughness=0, mana=3)


def test_partial_file_cannot_silently_pass(tmp_path):
    path = tmp_path / "input.gz"
    with gzip.open(path, "wt") as out:
        out.write(json.dumps({"name": "Missing id"}))
    with pytest.raises(ValueError, match="Incomplete input"):
        audit(path)
