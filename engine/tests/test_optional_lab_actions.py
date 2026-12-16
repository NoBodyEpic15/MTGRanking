import pytest

from app.card_intel.mechanics import describe
from app.simulator.mechanics_lab import Board, Permanent, activate, enter, next_turn


def land(name: str, *rules: str):
    return describe({"name": name, "type_line": "Land", "oracle_text": "\n".join(rules)})[0]


@pytest.mark.parametrize(
    ("face", "expected", "color", "index"),
    [
        (
            land(
                "Adarkar Wastes",
                "{T}: Add {C}.",
                "{T}: Add {W} or {U}. This land deals 1 damage to you.",
            ),
            "C",
            None,
            0,
        ),
        (
            land(
                "Quandrix Campus",
                "This land enters tapped.",
                "{T}: Add {G} or {U}.",
                "{4}, {T}: Scry 1. (Look at the top card of your library. "
                "You may put that card on the bottom.)",
            ),
            "U",
            "U",
            1,
        ),
    ],
)
def test_complete_optional_action_does_not_block_known_actions(face, expected, color, index):
    # The unmodeled line remains visible and has no index in the action list.
    assert face.unknown
    assert not face.blocking_text
    board = enter(Board({}), "source", face)
    # Start with the land untapped to exercise its explicit activations.
    board = next_turn(board)
    result, _ = activate(board, "source", index, color=color)
    assert result.pool == expected
    assert board.pool == ""
    with pytest.raises(ValueError, match="Unknown source or ability"):
        activate(board, "source", len(face.abilities))


@pytest.mark.parametrize(
    "rule",
    [
        "Whenever you tap a land for mana, scry 1.",
        "If you would draw a card, scry 1 instead.",
        "Creatures you control have \"{T}: Scry 1.\"",
        "{T}: Scry 1. Spells you cast this turn cost {1} more to cast.",
        "{T}: Scry X.",
    ],
)
def test_unmodeled_effects_are_blocking_even_with_a_known_option(rule):
    unsafe = land("Unmodeled", "{T}: Add {C}.", rule)
    assert unsafe.blocking_text == (rule,)
    with pytest.raises(ValueError, match="unmodeled text"):
        enter(Board({}), "source", unsafe)
    with pytest.raises(ValueError, match="Unmodeled board text"):
        activate(Board({"source": Permanent(unsafe)}), "source", 0)


@pytest.mark.parametrize(
    ("name", "kinds", "rule"),
    [
        (
            "Manabarbs",
            "Enchantment",
            "Whenever a player taps a land for mana, this enchantment deals 1 damage "
            "to that player.",
        ),
        ("Blood Moon", "Enchantment", "Nonbasic lands are Mountains."),
        ("Collector Ouphe", "Creature", "Activated abilities of artifacts can't be activated."),
        (
            "Suppression Field",
            "Enchantment",
            "Activated abilities cost {2} more to activate unless they're mana abilities.",
        ),
    ],
)
def test_external_rule_does_not_get_waived_by_a_known_tap(name, kinds, rule):
    modifier = describe({"name": name, "type_line": kinds, "oracle_text": rule})[0]
    source = land("Adarkar Wastes", "{T}: Add {C}.",
                  "{T}: Add {W} or {U}. This land deals 1 damage to you.")
    board = Board({"source": Permanent(source), "modifier": Permanent(modifier)})
    with pytest.raises(ValueError, match="Unmodeled board text"):
        activate(board, "source", 0)
