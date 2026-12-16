"""One-target spells, response timing and temporary stats in controlled positions."""

from dataclasses import replace

import pytest

from app.card_intel.mechanics import Draw, Modifier, describe
from app.card_intel.spells import compile_spell
from app.simulator.mechanics_lab import Board, Permanent, next_turn
from app.simulator.spell_lab import State, cast, cleanup, counter, resolve, use_permanent


def spell(text, cost="{1}"):
    return compile_spell(dict(name="Test", type_line="Instant", oracle_text=text, mana_cost=cost))


def permanent(line="Creature", text="", toughness=2, **options):
    face = describe(dict(name="Example", type_line=line, oracle_text=text))[0]
    return Permanent(face, toughness, **options)


BODY = permanent()
GEAR = permanent(
    "Artifact — Equipment",
    "Whenever equipped creature dies, draw two cards.",
    None,
    attached_to="c",
)
LIB = tuple(describe(dict(name=str(i), type_line="Land"))[0] for i in range(5))
DRAW = "Draw a card."
BOUNCE = spell("Return target creature to its owner's hand.\n" + DRAW)
COST = "As an additional cost to cast this spell, sacrifice a creature.\n"
REMOVAL = spell("Destroy target creature.")


def game(*cards, body=BODY, **options):
    return State(Board({"c": body, "gear": GEAR}, pool="CCC", **options), cards, LIB)


def test_instant_sacrifice_in_response_stops_bounce_and_its_draw():
    state = game(BOUNCE, spell(COST + "Draw two cards."))
    pending, _ = cast(state, 0, target="c")
    paid, _ = cast(pending, 0, sacrifices=("c",))
    assert paid.stack[-1] == Draw(2)
    triggered, _ = resolve(paid)
    drawn, _ = resolve(triggered)
    end, events = resolve(drawn)
    assert events == ("illegal_target",) and end.hand == LIB[:4]
    assert end.library == LIB[4:] and end.board.pool == "C"
    assert end.graveyard == (BODY.face, state.hand[1], BOUNCE)


def test_can_target_and_then_sacrifice_same_object_without_refund():
    card = spell(COST + "Destroy target creature.")
    pending, _ = cast(game(card), 0, target="c", sacrifices=("c",))
    after, _ = resolve(pending)
    end, events = resolve(after)
    assert events == ("illegal_target",) and end.hand == LIB[:2]
    assert end.board.pool == "CC" and end.graveyard == (BODY.face, card)


def test_targeting_does_not_change_raw_card_on_counter():
    pending, _ = cast(game(BOUNCE), 0, target="c")
    assert counter(pending, 0).graveyard == (BOUNCE,)
    result, events = resolve(pending)
    assert result.hand == (BODY.face, LIB[0]) and result.graveyard == (BOUNCE,)
    assert result.board.objects["gear"].attached_to is None
    assert not result.stack and events == ("resolve_spell", "hand", "draw")


def test_same_slot_with_new_incarnation_is_not_original_target():
    pending, _ = cast(game(BOUNCE), 0, target="c")
    replacement = replace(pending, board=Board({"c": permanent()}))
    result, events = resolve(replacement)
    assert events == ("illegal_target",) and not result.hand
    assert "c" in result.board.objects


def test_recheck_nonartifact_and_original_type():
    removal = spell("Destroy target nonartifact creature.")
    pending, _ = cast(game(removal), 0, target="c")
    artifact = replace(BODY, face=permanent("Artifact Creature").face)
    with pytest.raises(ValueError):
        cast(game(removal, body=artifact), 0, target="c")
    changed = replace(pending, board=Board({"c": artifact}))
    assert resolve(changed)[1] == ("illegal_target",)


def test_modification_does_not_replace_the_target():
    boost = spell("Target creature gets +3/+3 until end of turn.")
    shrink = spell("Target creature gets -2/-2 until end of turn.")
    first, _ = cast(game(shrink, boost), 0, target="c")
    second, _ = cast(first, 0, target="c")
    active, _ = resolve(second)
    end, _ = resolve(active)
    assert end.board.objects["c"].temporary == Modifier(1, 1)
    with pytest.raises(ValueError, match="cleanup"):
        next_turn(end.board)
    clean, _ = cleanup(end)
    assert clean.board.objects["c"].temporary == Modifier(0, 0)
    assert not clean.board.pool


def test_cleanup_removes_buff_then_checks_equipped_creature():
    gear = permanent(
        "Artifact — Equipment",
        "Equipped creature gets +1/-1.\n"
        "Whenever equipped creature dies, draw two cards.\nEquip {1}",
        None,
    )
    boost = spell("Target creature gets +1/+1 until end of turn.")
    board = Board({"gear": gear, "c": permanent(toughness=1)}, pool="CC")
    pending, _ = cast(State(board, (boost,), LIB), 0, target="c")
    with pytest.raises(ValueError):
        cleanup(pending)
    active, _ = resolve(pending)
    equipped, _ = use_permanent(active, "gear", 2, target="c", sorcery_window=True)
    assert "c" in equipped.board.objects
    end, events = cleanup(equipped)
    assert events == ("cleanup", "zero_toughness", "dies", "trigger")
    assert resolve(end)[0].hand == LIB[:2]


def test_cantrip_finishes_before_toughness_check():
    afflict = spell("Target creature gets -1/-1 until end of turn. Draw a card.")
    start = game(afflict, body=permanent(toughness=1))
    pending, _ = cast(start, 0, target="c")
    end, events = resolve(pending)
    assert events == ("resolve_spell", "modify", "draw", "zero_toughness", "dies", "trigger")
    assert end.hand == LIB[:1] and end.stack == (Draw(2),)
    assert end.graveyard == (afflict, BODY.face)
    assert resolve(end)[0].hand == LIB[:3]


@pytest.mark.parametrize(
    "line,replacement", [("Exile target creature.", False), ("Destroy target creature.", True)]
)
def test_exile_never_triggers_dies(line, replacement):
    pending, _ = cast(game(spell(line), exile_instead=replacement), 0, target="c")
    end, _ = resolve(pending)
    assert end.exile == (BODY.face,) and not end.stack


def test_token_bounce_does_not_add_a_card():
    pending, _ = cast(game(BOUNCE, body=permanent("Token Creature")), 0, target="c")
    end, _ = resolve(pending)
    assert end.hand == LIB[:1] and end.graveyard == (BOUNCE,) and not end.stack


def test_missing_or_unexpected_target_rejected_before_payment():
    state = game(REMOVAL, spell(DRAW))
    for index, target in [(0, None), (0, "gear"), (1, "c")]:
        with pytest.raises(ValueError):
            cast(state, index, target=target)
    assert state.board.pool == "CCC" and len(state.hand) == 2


@pytest.mark.parametrize(
    "text",
    [
        "Destroy target nonblack creature.",
        "Destroy target creature with flying.",
        "Destroy target creature an opponent controls.",
        "Exile target creature. Return it to the battlefield.",
        "Target creature gets +3/+3 and gains trample until end of turn.",
        "Return target creature card from your graveyard to your hand.",
        "Destroy target artifact. Draw a card. Discard a card.",
        "Destroy target creature. Destroy target artifact.",
        "Destroy up to one target creature.",
    ],
)
def test_unknown_conditions_and_extra_instructions_fail_closed(text):
    assert spell(text) is None
