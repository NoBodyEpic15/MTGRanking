"""Candidate eligibility, adversarial examples and party assignment."""

import pytest

from app.card_intel.signals import profile
from app.card_intel.strategy import graph


def offered(line="", mv=0, text="", **kwargs):
    p = profile(dict(name="Fixture", type_line=line, cmc=mv, oracle_text=text, **kwargs))
    return {s.channel for s in p.signals if s.direction == "provides"}


@pytest.mark.parametrize(
    ("channel", "positive", "negative"),
    [
        ("dice", "Roll a d20.", "Target opponent may roll a d20."),
        ("dice", "Roll two d6.", "Whenever you roll one or more dice, draw a card."),
        ("energy", "You get {E}{E}.", "You may pay {E}{E}."),
        ("surveil", "Surveil 2.", "Whenever you surveil, draw a card."),
        ("surveil", "Surveil 1.", "An opponent may surveil 1."),
        ("poison", "Toxic 2", "Corrupted — Draw a card."),
        ("face_up", "Disguise {2}", "Turn target creature face up."),
        ("convoke", "Convoke", "Whenever you cast another spell that has convoke, scry 2."),
    ],
)
def test_event_provider(channel, positive, negative):
    assert channel in offered(text=positive)
    assert channel not in offered(text=negative)


@pytest.mark.parametrize(
    ("kind", "accepted"),
    [
        ("Artifact", True),
        ("Enchantment Creature — Beast", True),
        ("Artifact — Equipment", False),
        ("Enchantment — Aura", False),
        ("Artifact Land", False),
        ("Creature — Beast", False),
    ],
)
def test_animation_threshold(kind, accepted):
    assert ("animate_mv4_plus" in offered(kind, 4)) == accepted
    assert "animate_mv4_plus" not in offered(kind, 3)


def test_printed_characteristics():
    assert "creature_mv4_plus" in offered("Artifact Creature", 4)
    assert "creature_mv4_plus" not in offered("Creature", 3)
    assert "creature_mv4_plus" not in offered("Instant // Creature", 6)
    assert "multicolored" not in offered("Instant", colors=["G"], color_identity=["G", "U"])
    assert "multicolored" in offered("Sorcery", colors=["G", "U"])
    assert "historic" in offered("Enchantment — Saga")
    assert "desert" in offered("Land — Desert")
    assert "outlaw" in offered("Creature — Warlock")
    assert "outlaw" not in offered("Creature — Wizard")


def test_full_party_requires_distinct_candidates_including_the_commander():
    leader = profile(
        dict(
            name="Leader",
            type_line="Creature — Rogue",
            oracle_text="If you have a full party, draw a card.",
        ),
        True,
    )

    def member(i, roles):
        return profile(dict(name=str(i), type_line="Creature — " + roles))

    cards = [leader, member(1, "Cleric Wizard"), member(2, "Warrior"), member(3, "Rogue")]
    partial = graph(cards)
    assert partial.total_links == 3 and not partial.strategies
    assert not graph(cards + [cards[1]]).strategies
    complete = graph(cards + [member(4, "Cleric")])
    assert complete.strategies[0].archetype == "party"
    assert complete.strategies[0].commanders == ["Leader"]
