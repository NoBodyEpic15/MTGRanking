"""Printed ability attributes remain independent of inferred deck connections."""

import pytest

from app.card_intel.signals import profile
from app.card_intel.strategy import graph


def inspect(text, line="Artifact"):
    return profile(dict(name="Source", type_line=line, oracle_text=text))


@pytest.mark.parametrize(
    ("line", "text", "expected"),
    [
        ("Artifact", "{T}: Add {C}{C}.", ["C"]),
        ("Land", "{T}: Add {U}, {B}, or {R}.", ["U", "B", "R"]),
        ("Land — Forest Island", "", ["U", "G"]),
        ("Basic Land — Plains", "({T}: Add {W}.)", ["W"]),
        ("Creature", "{T}: Add one mana of any color.", list("WUBRG")),
        ("Artifact", "{G}, {T}: Draw a card.", []),
        ("Land", "{T}: Add one mana of any color in your commander's color identity.", []),
        ("Instant", "Target opponent adds {G}.", []),
        ("Artifact", 'Create a Treasure token. (It has "{T}: Add one mana of any color.")', []),
        ("Aura", 'Enchanted creature has "{T}: Add {U}."', []),
    ],
)
def test_direct_mana_only(line, text, expected):
    assert inspect(text, line).colors_produced == expected


def test_restrictions_and_timing():
    p = inspect(
        "{T}: Add {G}. Spend this mana only to cast a creature spell.\n"
        "{1}: Draw a card. Activate only as a sorcery and only once each turn."
    )
    assert p.activation_speed == "mixed"
    assert p.conditions == [
        "Spend this mana only to cast a creature spell",
        "only as a sorcery",
        "only once each turn",
    ]
    assert inspect("Whenever you draw a card, gain 1 life.").activation_speed == "triggered"
    assert (
        inspect("{1}: Draw a card. Activate only as a sorcery.").activation_speed == "sorcery_speed"
    )
    assert inspect("{1}: Draw a card. Activate only during combat.").activation_speed is None
    assert inspect("Draw a card.", "Instant").activation_speed is None


def test_tap_cost_and_haste():
    assert inspect("{T}: Add {U}.", "Creature").summoning_sick_relevant is True
    assert inspect("Flying, haste\n{Q}: Draw a card.", "Creature").summoning_sick_relevant is False
    assert inspect("{T}: Add {U}.").summoning_sick_relevant is None
    assert (
        inspect(
            "Tap another creature you control: Draw a card.", "Creature"
        ).summoning_sick_relevant
        is None
    )
    assert (
        inspect(
            "{T}: Target creature gains flying, haste and vigilance.", "Creature"
        ).summoning_sick_relevant
        is True
    )


@pytest.mark.parametrize("layout", ["modal_dfc", "transform"])
def test_back_side_is_explanatory_only(layout):
    data = dict(
        name="Front // Back",
        layout=layout,
        colors=["G", "U"],
        keywords=["Cycling"],
        card_faces=[
            dict(name="Front", type_line="Creature — Elf", colors=["G"], oracle_text=""),
            dict(name="Back", type_line="Land — Island", oracle_text="{T}: Draw a card."),
        ],
    )
    p = profile(data, True)
    assert p.name == "Front // Back" and p.commander
    assert not p.colors_produced
    assert {s.channel for s in p.back_face_signals} >= {"draw", "mana:U"}
    assert {s.channel for s in p.signals} == {"kindred:elf"}
    assert graph([p, inspect("Whenever you draw a card, gain 1 life.")]).total_links == 0
    data["layout"] = "adventure"
    assert not profile(data).back_face_signals
