import pytest

from app.card_intel.signals import profile
from app.card_intel.strategy import graph

EXILE = "Whenever you discard a card, exile that card from your graveyard."


def card(name, oracle_text):
    return profile({"name": name, "oracle_text": oracle_text})


def discard_signals(value, direction):
    return [s for s in value.signals if s.channel == "discard" and s.direction == direction]


@pytest.mark.parametrize(
    ("text", "provides"),
    [
        ("Discard your hand, Sacrifice this artifact: Add three mana of any one color.", True),
        ("{1}{R}, Discard a card: Draw a card. Activate only if this creature is attacking.", True),
        ("As an additional cost to cast this spell, discard a card.\nDraw two cards.", True),
        (
            "As an additional cost to cast this spell, sacrifice an artifact or discard a card.",
            True,
        ),
        ("You may sacrifice a creature or discard a creature card. If you do, draw a card.", True),
        ("Each opponent may sacrifice a creature or discard a card.", False),
        ("Equip—Pay {3} or discard a card.", True),
        ("Ward—Discard a card.", False),
        ("Draw two cards, then discard two cards.", True),
        ("Cycling {2} ({2}, Discard this card: Draw a card.)", True),
        ("{1}, Discard a card: Draw a card. Any player may activate this ability.", False),
        ("{1}: Draw a card, then discard a card. Any player may activate this ability.", False),
        ("Discard a card: Draw a card. Only your opponents may activate this ability.", False),
        ("Target opponent discards two cards.", False),
        ("Each player discards their hand, then draws seven cards.", False),
        ("If an effect causes you to discard a card, discard it instead.", False),
        ("Choose one — Draw a card or discard a card.", False),
        ('Creatures you control have "{T}, Discard a card: Draw a card."', False),
    ],
)
def test_discard_source_requires_a_controller_instruction_or_cost(text, provides):
    assert bool(discard_signals(card("Fixture", text), "provides")) is provides


def test_discard_cost_feeds_real_payoffs_and_linked_access_but_not_exile_only():
    diamond = card(
        "Lion's Eye Diamond",
        "Discard your hand, Sacrifice this artifact: Add three mana of any one color. "
        "Activate only as an instant.",
    )
    looting = card("Faithless Looting", "Draw two cards, then discard two cards.")
    necro = card(
        "Necropotence",
        f"Skip your draw step.\n{EXILE}\n"
        "Pay 1 life: Exile the top card of your library face down. Put that card into your hand "
        "at the beginning of your next end step.",
    )
    bag = card(
        "Bag of Holding",
        f"{EXILE}\n"
        "{4}, {T}, Sacrifice this artifact: Return all cards exiled with this artifact "
        "to their owner's hand.",
    )
    construct = card(
        "Containment Construct",
        "Whenever you discard a card, you may exile that card from your graveyard. "
        "If you do, you may play that card this turn.",
    )
    rielle = card(
        "Rielle, the Everwise",
        "Whenever you discard one or more cards for the first time each turn, "
        "draw that many cards.",
    )
    toluz = card(
        "Toluz, Clever Conductor",
        "Whenever you discard one or more cards, exile them from your graveyard.\n"
        "When Toluz dies, put the cards exiled with it into their owner's hand.",
    )
    actual = {
        (link.source, link.target)
        for link in graph([diamond, looting, necro, bag, construct, rielle, toluz]).links
        if link.channel == "discard"
    }
    assert actual == {
        (source.name, target.name)
        for source in (diamond, looting)
        for target in (bag, construct, rielle, toluz)
    }
    assert "Return all cards exiled with this artifact" in discard_signals(bag, "uses")[0].evidence
    assert "When Toluz dies" in discard_signals(toluz, "uses")[0].evidence


def test_exile_payoff_requires_access_to_those_cards():
    other = card(
        "Fixture",
        f"{EXILE}\nWhen Toluz dies, put the cards exiled with it into their owner's hand."
    )
    assert not discard_signals(other, "uses")


@pytest.mark.parametrize(
    ("name", "text"),
    [
        (
            "Archfiend of Ifnir",
            "Whenever you cycle or discard another card, put a -1/-1 counter "
            "on each creature your opponents control.",
        ),
        (
            "Inti, Seneschal of the Sun",
            "Whenever you discard one or more cards, exile the top card of your library. "
            "You may play that card until your next end step.",
        ),
        (
            "Moonstone, Harsh Mistress",
            "Whenever you discard a card, you may exile that card from your graveyard. "
            "If you do, until the end of your next turn, you may play that card.",
        ),
        (
            "Currency Converter",
            "Whenever you discard a card, you may exile that card from your graveyard.\n"
            "{T}: Put a card exiled with this artifact into its owner's graveyard. "
            "If it's a land card, create a Treasure token. "
            "If it's a nonland card, create a 2/2 black Rogue creature token.",
        ),
    ],
)
def test_conditional_discard_payoffs_keep_local_or_linked_benefits(name, text):
    assert discard_signals(card(name, text), "uses")


def test_multiple_exile_instructions_make_separate_retrieval_ambiguous():
    value = card(
        "Fixture",
        f"{EXILE}\nWhen this artifact enters, exile the top card of your library.\n"
        "{4}, {T}: Return all cards exiled with this artifact to their owner's hand.",
    )
    assert not discard_signals(value, "uses")
