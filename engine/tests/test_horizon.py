"""Known-hand checks for timing, printed land restrictions and mana forecasts."""

import numpy as np
import pytest

from app.simulator import Card, Deck
from app.simulator.horizon import HorizonPilot
from app.simulator.land_entry import land_entry, tapped
from app.simulator.triggers import compile_rules

TAP = Card("Tapped", 0, land=True, tapped=True, source="G")
FAST = Card("Ready", 0, land=True, source="U")
BOSS = Card("Leader", 2, pips=("G", "U"), creature=True)
BLANK = Card("Blank", 20)
DECK = Deck((BOSS,), (BLANK,) * 99)


def pilot(hand, rules=None, plan=True):
    p = HorizonPilot(DECK, np.random.default_rng(42), rules or {}, lookahead=plan)
    p.hand = list(hand)
    return p


def rule(text, line="Creature"):
    return compile_rules("Example", line, text, extended=True)


def test_tapped_land_first_preserves_both_colors_next_turn():
    a = pilot([FAST, TAP], plan=False)
    b = pilot([FAST, TAP])
    for p in (a, b):
        p.turn(1)
        p.turn(2)
    assert a.first == 0 and b.first == 2
    assert b.land_plays == [(1, "Tapped"), (2, "Ready")]
    assert b.changed_lands == 1


def test_future_draw_cannot_affect_first_land():
    a, b = pilot([FAST, TAP]), pilot([FAST, TAP])
    b.lib[-2] = FAST
    assert a.turn(1) == b.turn(1)
    assert a.land_plays == b.land_plays


def test_preland_listener_can_only_spend_old_mana():
    source = Card("Source", 1, creature=True)
    rules = {
        "Source": rule(
            "Landfall — Whenever a land you control enters, you gain 1 life and draw a card."
        )
    }
    p = pilot([source, FAST], rules)
    p.sources = ["C"]
    p.turn(1)
    assert p.before_land == 1 and p.drawn == 1 and p.life == 41
    assert p.pool == ["U"] and p.fired[0].path == ("Ready", "Source")
    q = pilot([source, FAST], rules)
    q.turn(1)
    assert q.before_land == 0 and not q.fired and source in q.board
    q.hand.append(TAP)
    q.turn(2)
    assert q.drawn == 1 and q.life == 41


def test_no_virtual_lands_for_rocks_and_temporary_mana_expires():
    source = Card("Source", 1, creature=True)
    rules = {"Source": rule("Landfall — Whenever a land you control enters, add {C}{C}.")}
    p = pilot([TAP], rules)
    p.board = [source]
    p.turn(1)
    assert p.pool == ["C", "C"]
    p.turn(2)
    assert p.pool == ["G"] and len(p.fired) == 1


def test_landfall_tokens_fire_entrance_but_never_spell_cast():
    rules = {
        "Source": rule(
            "Landfall — Whenever a land you control enters, create two "
            "1/1 green Elf creature tokens."
        ),
        "Watch": rule("Whenever another creature enters, you gain 1 life."),
        "Cast": rule("Whenever you cast a creature spell, draw a card."),
    }
    p = pilot([FAST], rules)
    p.board = [Card(n, 1, creature=True) for n in rules]
    p.turn(1)
    assert p.life == 42 and p.tokens == 2 and not p.drawn
    assert p.fired[-1].path == ("Ready", "Source", "Watch")


def test_constellation_once_on_self_and_other_enchantments():
    rules = {
        "Watch": rule(
            "Constellation — Whenever this creature or another "
            "enchantment you control enters, draw a card.",
            "Enchantment Creature",
        ),
        "Other": rule("", "Enchantment"),
    }
    p = pilot([Card("Watch", 1, creature=True), Card("Other", 2, enabler=True)], rules)
    p.sources = ["C"] * 3
    p.turn(1)
    assert p.drawn == 2


def test_artifact_tokens_count_once_per_matching_listener():
    rules = {
        "Metal": rule(
            "Whenever an artifact you control enters, this creature "
            "deals 1 damage to each opponent."
        ),
        "Maker": rule("Create two 1/1 colorless Thopter artifact creature tokens.", "Sorcery"),
    }
    p = pilot([Card("Maker", 1)], rules)
    p.board = [Card("Metal", 2, creature=True)]
    p.sources = ["C"]
    p.turn(1)
    assert p.tokens == 2 and p.fired[-1].effect.outcome == "damage_each"
    assert p.fired[-1].amount == 2


@pytest.mark.parametrize(
    "text",
    [
        "Landfall — Whenever a land you control enters, you may pay {1}. If you do, draw a card.",
        "Whenever a land you control enters tapped, draw a card.",
        "Whenever an opponent plays a land, draw a card.",
        "Whenever an artifact you control enters, create a 1/1 "
        "colorless Thopter artifact creature token.",
    ],
)
def test_unsupported_conditions_do_not_fire(text):
    assert not rule(text).effects


def test_land_checks_use_correct_zone_and_types():
    basic = land_entry("Basic Land — Plains", "")
    dual = land_entry("Land — Mountain Plains", "")
    reveal = land_entry(
        "Land",
        "As this land enters, you may reveal a Plains or Island card "
        "from your hand. If you don't, this land enters tapped.",
    )
    check = land_entry("Land", "This land enters tapped unless you control a Mountain or a Plains.")
    assert tapped(TAP, reveal, [dual], [], 3)
    assert not tapped(TAP, reveal, [], [dual], 3)
    assert not tapped(TAP, check, [dual], [], 3)
    assert tapped(TAP, check, [], [dual], 3)
    battle = land_entry(
        "Land", "This land enters tapped unless you control two or more basic lands."
    )
    assert tapped(TAP, battle, [basic, dual], [], 3)
    assert not tapped(TAP, battle, [basic, basic], [], 3)
    crowd = land_entry("Land", "This land enters tapped unless you have two or more opponents.")
    assert tapped(TAP, crowd, [], [], 1)
    assert not tapped(TAP, crowd, [], [], 3)


def test_slow_fast_and_gate_conditions():
    default = land_entry("Land", "")
    slow = land_entry("Land", "This land enters tapped unless you control two or more other lands.")
    fast = land_entry(
        "Land", "This land enters tapped unless you control two or fewer other lands."
    )
    assert tapped(TAP, slow, [default], [], 3)
    assert not tapped(TAP, slow, [default] * 2, [], 3)
    assert not tapped(TAP, fast, [default] * 2, [], 3)
    assert tapped(TAP, fast, [default] * 3, [], 3)
    gate = land_entry("Land — Gate", "This land enters tapped.")
    force = land_entry("Land — Gate", "Gates you control enter untapped.")
    assert not tapped(TAP, gate, [force], [], 3)
    assert tapped(TAP, gate, [], [force], 3)
