import pytest

from app.card_intel.signals import profile
from app.card_intel.strategy import graph


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Whenever an opponent draws a card, you may draw two cards.", {"draw"}),
        ("Whenever an opponent draws a card, it deals 1 damage to that player.", set()),
        ("Whenever an opponent discards a noncreature, nonland card, draw a card.", {"draw"}),
        ("Target opponent draws two cards, then that player discards a card.", set()),
        ("Each opponent creates a Food token and gains 3 life.", set()),
        ("Target player loses 1 life and you gain 1 life.", {"life_gain"}),
        ("Scry 2, then draw a card.", {"draw"}),
        ("You may discard a card. If you do, draw two cards.", {"draw"}),
        ("Sacrifice a creature: You gain life equal to its toughness.", {"life_gain"}),
        ("If you would draw a card, draw two cards instead.", set()),
        ("If you would gain life, you gain that much life plus 1 instead.", set()),
        ("Counter target spell or draw a card.", set()),
        ("Creatures with lifelink have haste.", set()),
        ("This creature has lifelink as long as you control a Desert.", {"life_gain"}),
        ("{T}: Creatures you control gain flying and lifelink until end of turn.", {"life_gain"}),
        ("Lifelink (Damage also causes you to gain that much life.)", {"life_gain"}),
    ],
)
def test_resource_provider_requires_a_controller_effect(text, expected):
    card = profile({"name": "Fixture", "type_line": "Creature", "oracle_text": text})
    supplies = {s.channel for s in card.signals if s.direction == "provides"}
    assert supplies & {"draw", "life_gain", "token"} == expected


def test_only_generic_cycling_payoff_links_other_cyclers():
    cycled = profile({"name": "Cycler", "oracle_text": "Cycling {2}"})
    local = profile({"name": "Local", "oracle_text": "When you cycle this card, draw a card."})
    payoff = profile({"name": "Payoff", "oracle_text": "Whenever you cycle a card, draw a card."})
    links = graph([cycled, local, payoff]).links
    assert {link.target for link in links if link.channel == "cycling"} == {"Payoff"}
