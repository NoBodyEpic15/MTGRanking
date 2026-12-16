"""Printed alternatives retain separate evidence on the profile."""

import pytest

from app.card_intel.signals import profile
from app.card_intel.strategy import graph

# Minimal snapshots of the printed Oracle inputs, including the combined MV.
CASES = (
    (
        "split", "Depose", "{1}{W/U}", "Instant", "Tap target creature.\nDraw a card.",
        "Deploy", "{2}{W}{U}", "Instant",
        "Create two 1/1 colorless Thopter artifact creature tokens with flying, "
        "then you gain 1 life for each creature you control.",
        6, "creature_token",
    ),
    (
        "adventure", "Virtue of Persistence", "{5}{B}{B}", "Enchantment",
        "At the beginning of your upkeep, put target creature card from a graveyard onto "
        "the battlefield under your control.",
        "Locthwain Scorn", "{1}{B}", "Sorcery — Adventure",
        "Target creature gets -3/-3 until end of turn. You gain 2 life.", 7, "life_gain",
    ),
    (
        "split", "Commit", "{3}{U}", "Instant",
        "Put target spell or nonland permanent into its owner's library second from the top.",
        "Memory", "{4}{U}{U}", "Sorcery",
        "Aftermath (Cast this spell only from your graveyard. Then exile it.)\n"
        "Each player shuffles their hand and graveyard into their library, then draws seven cards.",
        10, "draw",
    ),
    (
        "split", "Moldering Gym", "{2}{G}", "Enchantment — Room",
        "When you unlock this door, search your library for a basic land card, "
        "put it onto the battlefield tapped, then shuffle.",
        "Weight Room", "{5}{G}", "Enchantment — Room",
        "When you unlock this door, manifest dread, then put three +1/+1 counters "
        "on that creature.",
        9, "animate_mv4_plus",
    ),
    (
        "prepare", "Adventurous Eater", "{2}{B}", "Creature — Human Warlock",
        "This creature enters prepared.", "Have a Bite", "{B}", "Sorcery",
        "Put a +1/+1 counter on target creature. You gain 1 life.", 3, "life_gain",
    ),
    (
        "flip", "Nezumi Graverobber", "{1}{B}", "Creature — Rat Rogue",
        "{1}{B}: Exile target card from an opponent's graveyard. "
        "If no cards are in that graveyard, flip this creature.",
        "Nighteyes the Desecrator", "", "Legendary Creature — Rat Wizard",
        "{4}{B}: Put target creature card from a graveyard onto the battlefield "
        "under your control.",
        2, "legendary_creature",
    ),
)


@pytest.mark.parametrize(
    ("layout", "front", "cost", "type_line", "text", "back", "back_cost", "back_type",
     "back_text", "cmc", "extra"),
    CASES,
)
def test_supported_alternates_are_explanatory(
    layout, front, cost, type_line, text, back, back_cost, back_type, back_text, cmc, extra,
):
    source = profile({
        "name": f"{front} // {back}", "layout": layout, "cmc": cmc, "card_faces": [
            {"name": front, "mana_cost": cost, "type_line": type_line, "oracle_text": text},
            {"name": back, "mana_cost": back_cost, "type_line": back_type,
             "oracle_text": back_text},
        ],
    })
    assert source.name == f"{front} // {back}"
    assert extra not in {signal.channel for signal in source.signals}
    assert extra in {signal.channel for signal in source.back_face_signals}


def test_aftermath_alternate_draw_does_not_create_strategy_link():
    memory = profile({
        "name": "Commit // Memory", "layout": "split", "cmc": 10, "card_faces": [
            {"name": "Commit", "type_line": "Instant", "mana_cost": "{3}{U}"},
            {"name": "Memory", "type_line": "Sorcery", "mana_cost": "{4}{U}{U}",
             "oracle_text": CASES[2][-3]},
        ],
    })
    payoff = profile({"name": "Payoff", "oracle_text": "Whenever you draw a card, gain 1 life."})
    assert any(signal.channel == "draw" for signal in memory.back_face_signals)
    assert graph([memory, payoff]).total_links == 0
