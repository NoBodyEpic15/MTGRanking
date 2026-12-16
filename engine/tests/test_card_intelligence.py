"""Small adversarial fixtures for the evidence graph and its matched controls."""

import pytest

from app.card_intel.mechanic_extractor import extract_card_mechanics
from app.card_intel.signals import profile
from app.card_intel.strategy import graph, inspect_deck
from app.importers.models import ResolvedDeckCard
from benchmarks.strategy_audit import rows


def card(name, text="", leader=False, line=""):
    return profile({"name": name, "oracle_text": text, "type_line": line}, leader)


def channels(p, direction="provides"):
    return {s.channel for s in p.signals if s.direction == direction}


@pytest.mark.parametrize(
    ("text", "absent"),
    [
        ("Whenever you draw a card, gain 1 life.", "draw"),
        ("Whenever you sacrifice a creature, draw a card.", "sacrifice_creature"),
        ("Target opponent may draw two cards.", "draw"),
        ("If one or more tokens would be created under your control, double them.", "token"),
        ("If one or more +1/+1 counters would be put on a creature, double them.", "counter"),
        ("Destroy target creature. Its controller creates a 3/3 Beast creature token.", "token"),
        ("Create a Treasure token.", "creature_token"),
        ("Islandcycling {2}", "draw"),
        ("Flying // Cycling {2}", "cycling"),
        ("Flying (This creature can't be blocked.)", "blink"),
    ],
)
def test_no_accidental_supply(text, absent):
    assert absent not in channels(card("Example", text))


def test_condition_and_origin_are_auditable():
    text = "Whenever you draw your second card each turn, create a 1/1 Cat creature token."
    result = extract_card_mechanics({"name": "Engine", "oracle_text": text})
    assert result["creates_tokens"]
    assert {s["evidence"] for s in result["signals"]} == {text}
    assert ("draw", "uses") in {(s["channel"], s["direction"]) for s in result["signals"]}
    assert {"cycling", "draw", "discard"} <= channels(card("Cycle", "Cycling {2}"))


def test_token_outlet_and_death_trigger_are_directional():
    profiles = [
        card("Maker", "Create a 1/1 Soldier creature token."),
        card("Rock", "Create a Treasure token."),
        card("Outlet", "Sacrifice a creature: Draw a card."),
        card("Payoff", "Whenever a creature you control dies, gain 1 life."),
    ]
    edges = {(e.source, e.target, e.channel) for e in graph(profiles).links}
    assert edges == {
        ("Maker", "Outlet", "creature_token"),
        ("Outlet", "Payoff", "sacrifice_creature"),
    }


def test_direct_threshold_deduplication_and_preview():
    lead = card("A", "Whenever you cycle a card, gain 1 life.", True)
    partner = card("B", "Cycling {2}", True)
    main = [card(str(i), "Cycling {2}") for i in range(4)]
    assert not graph([lead, partner, *main[:2], main[0]]).strategies
    deck = [lead, partner, *main]
    result = graph(deck, limit=1)
    assert graph(deck[::-1], limit=1) == result
    assert result.total_links == 5 and len(result.links) == 1
    hidden = graph(deck, limit=0).strategies[0]
    assert hidden.truncated_link_count == hidden.untruncated_edge_count == 5
    assert hidden.model_copy(update={"truncated_link_count": 4}) == result.strategies[0]
    assert result.strategies[0].commanders == ["A"]
    assert result.strategies[0].direct_support == list("0123")


def test_mainboard_theme_and_no_self_loops():
    creatures = [card(str(i), line="Creature — Elf") for i in range(4)]
    lords = [
        card(n, "Other Elves you control get +1/+1.", line="Creature — Elf") for n in ("A", "B")
    ]
    result = graph(creatures + lords)
    assert result.strategies[0].archetype == "kindred:elf"
    assert not result.strategies[0].commanders
    assert result.total_links == 10 and all(e.source != e.target for e in result.links)


def entry(name, text="", color="U", resolved=True):
    return ResolvedDeckCard(
        input_name=name,
        name=name,
        section="mainboard",
        resolved=resolved,
        match_method="exact_name" if resolved else "unresolved",
        oracle_text=text,
        color_identity=[color],
    )


def test_controls_exclude_color_mismatch_and_duplicate_commander():
    a = entry("A", "Whenever you cycle a card, gain 1 life.")
    b = entry("B")
    main = [entry(str(i), "Cycling {2}") for i in range(3)]
    result = inspect_deck([a], [*main, main[0], entry("Missing", resolved=False)])
    assert result.skipped == ["Missing"] and len(result.profiles) == 4
    meta = {"name": "test", "set_code": "fixture"}
    cases = [
        (meta, ([lead], cards), "")
        for lead, cards in [(a, main), (b, []), (entry("C", color="G"), []), (entry("D"), [a])]
    ]
    first = next(rows(cases))
    assert first["controls"] == first["wins"] == 1
    assert first["control_hits"] == 0
