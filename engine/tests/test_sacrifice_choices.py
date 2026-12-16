import pytest

from app.card_intel.sacrifice import parse_sacrifice
from app.card_intel.signals import profile

COST = "As an additional cost to cast this spell, sacrifice an artifact or creature."
BOARD = {
    "servo": {"artifact", "creature"},
    "clue": {"artifact"},
    "elf": {"creature"},
    "forest": {"land"},
}


def channels(text):
    p = profile({"name": "Example", "oracle_text": text, "type_line": "Instant"})
    return {s.channel for s in p.signals if s.direction == "provides"}


def test_one_cost_multiple_types():
    c = parse_sacrifice(COST)
    assert c.actor == "controller" and c.timing == "cast" and not c.optional
    assert c.kinds == ("artifact", "creature")
    assert c.candidates(BOARD, source_id="spell") == {"servo", "clue", "elf"}
    assert c.candidates({}, source_id="spell") == set()
    assert {"sacrifice_creature", "sacrifice_artifact", "draw"} <= channels(
        COST + "\nDraw two cards."
    )


def test_another_checks_identity_across_both_options():
    c = parse_sacrifice("{2}, {T}, Sacrifice another creature or artifact: Draw a card.")
    assert c.timing == "activate" and not c.optional
    assert c.candidates(BOARD, source_id="servo") == {"clue", "elf"}


@pytest.mark.parametrize(
    "text,actor",
    [
        ("Each opponent sacrifices a creature of their choice.", "each_opponent"),
        ("Target opponent sacrifices an artifact or creature.", "target_opponent"),
    ],
)
def test_opponent_has_no_controller_outlet(text, actor):
    c = parse_sacrifice(text)
    assert c.actor == actor and not c.optional and c.timing == "resolution"
    assert not channels(text) & {"sacrifice_creature", "sacrifice_artifact"}


@pytest.mark.parametrize(
    "text,timing",
    [
        ("Kicker—Sacrifice an artifact or creature.", "kicker"),
        ("When this creature enters, you may sacrifice an artifact or creature.", "resolution"),
        (
            "When this enchantment enters, you may sacrifice another enchantment or creature.",
            "resolution",
        ),
    ],
)
def test_optional(text, timing):
    c = parse_sacrifice(text)
    assert c.optional and c.timing == timing and c.evidence == text
    assert "sacrifice_creature" in channels(text)


@pytest.mark.parametrize(
    "text",
    [
        "Whenever you sacrifice a creature, draw a card.",
        "Sacrifice a creature with flying: Draw a card.",
        "Sacrifice an artifact and a creature: Draw a card.",
        "As an additional cost to cast this spell, pay {4} or sacrifice an artifact or creature.",
        "Sacrifice two creatures: Draw two cards.",
    ],
)
def test_typed_parser_declines_unsupported_actions(text):
    assert parse_sacrifice(text) is None
