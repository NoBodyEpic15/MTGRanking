"""Cross-card constraints and direct theme evidence."""

from app.card_intel.signals import profile
from app.card_intel.strategy import graph


def card(name, text, leader=False):
    return profile(dict(name=name, type_line="Creature", oracle_text=text), leader)


def test_treasure_cannot_feed_creature_token_replacement():
    replacement = card(
        "A",
        "If one or more creature tokens would be created under your control, "
        "create that many 4/4 Angel creature tokens instead.",
    )
    result = graph(
        [
            replacement,
            card("B", "Create a Treasure token."),
            card("C", "Create a 1/1 green Elf creature token."),
        ]
    )
    assert [(e.source, e.target, e.channel) for e in result.links] == [("C", "A", "creature_token")]


def test_generic_sacrifice_cost_is_a_link_but_insufficient_theme_evidence():
    makers = [card(str(i), "Create a 1/1 red Goblin creature token.") for i in range(3)]
    cost = "Sacrifice another creature: Draw a card."
    generic = graph([card("Leader", cost, True), *makers])
    assert generic.total_links == 3 and not generic.strategies
    for ability in (
        "Creature tokens you control get +1/+1.",
        "Create a 1/1 red Goblin creature token.",
        "Draw cards equal to the number of creature tokens you control.",
    ):
        dedicated = graph([card("Leader", cost + "\n" + ability, True), *makers])
        assert dedicated.strategies[0].direct_support == ["0", "1", "2"]


def test_generic_outlets_alone_do_not_anchor_a_token_maker():
    leader = card("A", "Create a 1/1 red Goblin creature token.", True)
    board = [card(str(i), "Sacrifice a creature: Draw a card.") for i in range(3)]
    result = graph([leader, *board])
    assert len(result.links) == 3 and not result.strategies


def test_two_self_references_do_not_form_a_counter_link():
    a = card("Alpha, Leader", "Whenever you draw a card, put a +1/+1 counter on Alpha.", True)
    b = card("B", "Whenever a +1/+1 counter is put on this creature, draw a card.")
    c = card("C", "Put a +1/+1 counter on target creature.")
    d = card("D", "Creatures you control with +1/+1 counters on them have reach.")
    pairs = {(e.source, e.target) for e in graph([a, b, c, d]).links if e.channel == "counter"}
    assert pairs == {("Alpha, Leader", "D"), ("C", "B"), ("C", "D")}


def test_defender_permission_matches_printed_keyword():
    lead = card(
        "Wall leader", "Creatures you control can attack as though they didn't have defender.", True
    )
    defenders = [card(str(i), "Defender (This creature can't attack.)") for i in range(3)]
    result = graph([lead, *defenders, card("Grant", "Target creature gains defender.")])
    assert result.strategies[0].archetype == "defender"
    assert result.strategies[0].direct_support == ["0", "1", "2"]
