"""Order-sensitive payment and trigger tests with known hands and deterministic draws."""

from dataclasses import replace

import numpy as np
import pytest

from app.simulator import Card, Deck
from app.simulator.triggers import TriggerPilot, compile_rules, reserve
from benchmarks.trigger_study import observe

LEADER = Card("Captain", 1, pips=("G",), creature=True)
MAKER = Card("Foundry", 1)
WATCHER = Card("Bell", 1)
FILLER = Card("Blank", 10)
DECK = Deck((LEADER,), (FILLER,) * 99)
RULES = {
    LEADER.name: compile_rules(LEADER.name, "Creature", ""),
    MAKER.name: compile_rules(
        MAKER.name,
        "Artifact",
        "Whenever you cast a creature spell, create a 1/1 white Soldier creature token.",
    ),
    WATCHER.name: compile_rules(
        WATCHER.name,
        "Enchantment",
        "Whenever a creature you control enters, this enchantment deals 1 damage to each opponent.",
    ),
}


def pilot(plan=True, rules=None):
    p = TriggerPilot(DECK, np.random.default_rng(42), rules or RULES, plan=plan)
    p.sources = ["G", "C", "C"]
    p.hand = [MAKER, WATCHER]
    return p


def test_three_card_order_and_exact_path():
    greedy = pilot(False)
    greedy.turn(1)
    assert not greedy.fired
    planned = pilot()
    planned.turn(1)
    assert planned.reorders == 1 and not planned.pending
    assert planned.plays == [(1, "Bell"), (1, "Foundry"), (1, "Captain")]
    assert planned.tokens == 1 and planned.casts["Captain"] == 1
    assert planned.pool == []
    assert [(e.path, e.effect.outcome, e.amount) for e in planned.fired] == [
        (("Captain", "Foundry"), "tokens", 1),
        (("Captain", "Foundry", "Bell"), "damage_each", 1),
        (("Captain", "Bell"), "damage_each", 1),
    ]


def test_no_information_from_next_draw():
    one, two = pilot(), pilot()
    two.lib[0] = WATCHER
    one.turn(1)
    two.turn(1)
    assert one.fired == two.fired and one.pool == two.pool


def test_payments_preserve_pips_and_tax():
    assert reserve(["G", "C"], [(MAKER, 0), (LEADER, 0)]) == [["G"], []]
    assert reserve(["G", "C"], [(MAKER, 0), (LEADER, 2)]) is None
    assert reserve(["C", "C", "C"], [(WATCHER, 0), (MAKER, 0), (LEADER, 0)]) is None
    assert reserve(["C"], [(replace(MAKER, mana_supported=False), 0)]) is None
    assert reserve(["GU", "G"], [(LEADER, 0), (Card("Blue", 1, pips=("U",)), 0)]) == [["GU"], []]


def test_wipe_and_recast_keep_noncreature_listeners():
    p = pilot()
    p.turn(1)
    assert p.disrupt(wipe=True)
    assert not p.board and not p.tokens
    p.sources = ["G", "C"]
    p.turn(2)
    assert p.casts["Captain"] == 1
    p.sources.append("C")
    p.turn(3)
    assert p.tokens == 1 and p.recast == 3 and p.fired[-1].turn == 3


def test_two_token_entries_cause_two_life_gains_and_two_drains():
    cards = {
        "Lifegiver": compile_rules(
            "Lifegiver",
            "Creature",
            "Whenever another creature you control enters, you gain 1 life.",
        ),
        "Drain": compile_rules(
            "Drain", "Enchantment", "Whenever you gain life, each opponent loses 1 life."
        ),
        "Pair": compile_rules("Pair", "Sorcery", "Create two 1/1 white Soldier creature tokens."),
    }
    p = pilot(rules=cards)
    p.sources = ["C"] * 3
    p.hand = [Card("Lifegiver", 1, creature=True), Card("Drain", 1), Card("Pair", 1)]
    p.turn(1)
    assert p.tokens == 2 and p.life == 42
    assert p.fired[-1].path == ("Pair", "Lifegiver", "Drain")
    assert p.fired[-1].amount == 2
    p.disrupt(wipe=True)
    p.hand = [Card("Pair", 1)]
    p.turn(2)
    assert p.life == 42


def test_trigger_draw_changes_hand_and_never_triggers_on_own_cast():
    draw = Card("Reader", 1, creature=True)
    rules = dict(
        RULES,
        Reader=compile_rules(
            "Reader", "Creature", "Whenever you cast a creature spell, draw a card."
        ),
    )
    p = pilot(rules=rules)
    p.hand = [draw]
    p.turn(1)
    assert p.drawn == 1 and len(p.hand) == 2 and len(p.lib) == 90
    assert p.fired[0].path == ("Captain", "Reader")


@pytest.mark.parametrize(
    "line",
    [
        "Whenever you cast a creature spell, you may pay {2}. If you do, draw a card.",
        "Whenever you cast a creature spell, draw a card. This triggers only once each turn.",
        "When this creature enters, create a 1/1 Soldier creature token for each land you control.",
        "Whenever a creature you control enters, create a 1/1 white Soldier creature token.",
        "Whenever an opponent casts a spell, draw a card.",
        "Whenever you cast a creature spell, create a Treasure token.",
        "Whenever you cast a creature spell, target player draws a card.",
    ],
)
def test_unsupported_conditions_and_recursive_generation_are_skipped(line):
    assert not compile_rules("Example", "Creature", line).effects


def test_study_is_seeded():
    assert observe(DECK, RULES, 17, True, 5) == observe(DECK, RULES, 17, True, 5)
