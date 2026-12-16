import pytest

from app.card_intel.mechanics import Spending, describe
from app.simulator.mechanics_lab import (
    Board,
    ManaPayment,
    Permanent,
    activate,
    enter,
    next_turn,
    pay_printed_mana,
)


def face(kinds, text="", cost=None):
    return describe(dict(name="Test", type_line=kinds, oracle_text=text, mana_cost=cost))[0]


def generate(action, restriction, *, color=None, pool=""):
    text = f"{{T}}: Add {action}. Spend this mana only to {restriction}."
    board = enter(Board({}, pool=pool), "source", face("Artifact", text))
    return activate(board, "source", 0, color=color)[0]


def test_generic_payment_cannot_launder_creature_only_mana():
    board = generate("one mana of any color", "cast a creature spell", color="G", pool="G")
    with pytest.raises(ValueError):
        pay_printed_mana(board, face("Sorcery", cost="{1}{G}"))
    paid = pay_printed_mana(board, face("Artifact Creature — Golem", cost="{G}"))
    assert paid.pool == "G" and not paid.restricted
    assert len(board.restricted) == 1


def test_keep_unused_spending_rule_across_payments():
    board = generate("{C}{U}", "activate abilities")
    with pytest.raises(ValueError):
        pay_printed_mana(board, face("Artifact", cost="{0}{C}"))
    board = enter(board, "target", face("Artifact", "{U}: Draw a card."))
    paid, _ = activate(board, "target", 0)
    assert paid.draws == 1 and paid.restricted[0][0] == "C"
    assert not next_turn(paid).restricted


def test_ability_checks_source_not_target():
    board = generate("{C}{C}", "activate abilities of artifacts")
    board = enter(board, "gear", face("Artifact — Equipment", "Equip {2}"))
    board = enter(board, "body", face("Creature", "{1}: Draw a card."), toughness=1)
    with pytest.raises(ValueError):
        activate(board, "body", 0)
    paid, _ = activate(board, "gear", 0, target="body", sorcery_window=True)
    assert not paid.restricted and paid.objects["gear"].attached_to == "body"


def test_restricted_generic_and_required_color_use_distinct_units():
    board = generate("{U}", "cast an instant or sorcery spell", pool="C")
    assert not pay_printed_mana(board, face("Instant", cost="{1}{U}")).restricted
    with pytest.raises(ValueError):
        pay_printed_mana(board, face("Sorcery", cost="{U}{U}"))
    left = pay_printed_mana(board, face("Creature", cost="{1}"))
    assert not left.pool and left.restricted == board.restricted


@pytest.mark.parametrize("cost", ["{X}", "{G/U}", "{S}", None])
def test_unmodeled_printed_cost_cannot_be_free(cost):
    with pytest.raises(ValueError):
        pay_printed_mana(Board({}, pool="G"), face("Creature", cost=cost))


def test_unsupported_qualifier_blocks_the_entire_ability():
    text = "{T}: Add {G}. Spend this mana only to cast a creature spell of the chosen type."
    source = face("Land", text)
    assert source.unknown == (text,) and not source.abilities
    with pytest.raises(ValueError):
        activate(Board({"a": Permanent(source)}), "a", 0)


def test_same_mana_cannot_pay_for_a_spell_and_an_activation():
    board = generate("{U}", "cast an artifact spell or activate an ability")
    board = enter(board, "target", face("Enchantment", "{U}: Draw a card."))
    cast = pay_printed_mana(board, face("Artifact", cost="{U}"))
    with pytest.raises(ValueError):
        activate(cast, "target", 0)
    result, _ = activate(board, "target", 0)
    assert result.draws == 1 and not result.restricted


def test_reserve_artifact_mana_before_paying_generic_for_activation():
    board = generate("one mana of any color", "cast an artifact spell or activate an ability",
                     color="G", pool="U")
    board = enter(board, "lens", face("Artifact", "{1}: Draw a card."))
    future = ManaPayment("{G}", frozenset({"artifact"}))
    after, _ = activate(board, "lens", 0, reserve_for=(future,))
    assert not after.pool and after.restricted == board.restricted
    assert not pay_printed_mana(after, face("Artifact", cost="{G}")).restricted
    assert board.pool == "U" and board.draws == 0


def test_reservation_reassigns_an_earlier_colored_payment():
    shared = ("G", Spending(("artifact", "creature")))
    artifact_only = ("G", Spending(("artifact",)))
    board = Board({}, restricted=(shared, artifact_only))
    # Both units can pay for the artifact. The first is also needed by the creature.
    early = face("Artifact", cost="{G}")
    future = ManaPayment("{G}", frozenset({"creature"}))
    after = pay_printed_mana(board, early, reserve_for=(future,))
    assert not after.pool and after.restricted == (shared,)
    wrong = ManaPayment("{R}", frozenset({"creature"}))
    with pytest.raises(ValueError, match="Missing"):
        pay_printed_mana(board, early, reserve_for=(wrong,))


def test_printed_mana_guard_rejects_unknown_costs_outside_compiled_spell_path():
    spell = face("Instant", "As an additional cost to cast this spell, discard a card.", "{B}")
    with pytest.raises(ValueError, match="Unmodeled spell text"):
        pay_printed_mana(Board({}, pool="B"), spell)


def test_identity_mana_accepts_lowercase_identity():
    board = enter(
        Board({}, identity="gu"),
        "tower",
        face("Land", "{T}: Add one mana of any color in your commander's color identity."),
    )
    paid, _ = activate(board, "tower", 0, color="G")
    assert paid.pool == "G"
