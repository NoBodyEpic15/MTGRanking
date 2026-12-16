"""Engine regression cases. Independent validation fixtures live separately."""

import pytest

from app.card_intel.mechanics import Draw, Spending, describe
from app.card_intel.spells import compile_spell
from app.simulator.mechanics_lab import Board, ManaPayment, Permanent
from app.simulator.spell_lab import State, cast, counter, resolve, use_permanent


def spell(text, cost="{1}{B}", kind="Instant"):
    return compile_spell(dict(name="Synthetic", mana_cost=cost, type_line=kind, oracle_text=text))


def permanent(kinds, text="", **kwargs):
    face = describe(dict(name="Test", type_line=kinds, oracle_text=text))[0]
    return Permanent(face, **kwargs)


COST = "As an additional cost to cast this spell, "
DISPUTE = spell(
    COST + "sacrifice an artifact or creature.\nDraw two cards and create a Treasure token."
)
PAIR = spell(COST + "sacrifice two creatures.\nDraw three cards.", kind="Sorcery")
CHOICE = spell(COST + "sacrifice an artifact or discard a card.\nDraw two cards.")
ROCK = permanent("Artifact")
BODY = permanent("Creature", toughness=2)
GEAR = permanent(
    "Artifact — Equipment", "Whenever equipped creature dies, draw two cards.", attached_to="x"
)
LIBRARY = tuple(describe(dict(name=str(i), type_line="Land"))[0] for i in range(8))


def start(cards=(DISPUTE,), objects=None, pool="CB", **kwargs):
    return State(
        Board(objects if objects is not None else {"x": BODY, "gear": GEAR}, pool=pool, **kwargs),
        cards,
        LIBRARY,
    )


def test_trigger_above_spell_and_counter_preserves_cost_and_trigger():
    original = start()
    pending, events = cast(original, 0, sacrifices=("x",))
    assert events == ("pay_mana", "sacrifice", "dies", "cast", "trigger")
    assert pending.stack == (DISPUTE, Draw(2)) and not pending.hand
    assert pending.graveyard == (BODY.face,) and not pending.board.pool
    assert pending.board.objects["gear"].attached_to is None
    assert original.board.objects["gear"].attached_to == "x"
    assert original.board.pool == "CB" and original.hand == (DISPUTE,)
    with pytest.raises(ValueError):
        counter(pending, 1)
    denied = counter(pending, 0)
    after, _ = resolve(denied)
    assert after.hand == LIBRARY[:2] and after.graveyard == (BODY.face, DISPUTE)
    assert set(after.board.objects) == {"gear"} and not after.stack
    trigger, _ = resolve(pending)
    assert trigger.hand == LIBRARY[:2] and trigger.stack == (DISPUTE,)
    assert counter(trigger, 0).hand == LIBRARY[:2]
    result, events = resolve(trigger)
    assert events == ("resolve_spell", "draw", "create:Treasure")
    assert result.hand == LIBRARY[:4] and result.library == LIBRARY[4:]
    spent, _ = use_permanent(result, "token-1", 0, color="G")
    assert spent.board.pool == "G" and spent.graveyard == result.graveyard
    with pytest.raises(ValueError):
        use_permanent(spent, "token-1", 0, color="B")


def test_exile_replaces_death_but_pays_cost():
    pending, events = cast(start(exile_instead=True), 0, sacrifices=("x",))
    assert "exile" in events and "dies" not in events
    assert pending.exile == (BODY.face,) and pending.stack == (DISPUTE,)
    assert resolve(pending)[0].hand == LIBRARY[:2]


@pytest.mark.parametrize(
    "obj,pool",
    [
        (ROCK, "CC"),
        (BODY, "B"),
        (permanent("Land"), "CB"),
        (permanent("Artifact", sacrificable=False), "CB"),
        (permanent("Artifact", "Unknown ability."), "CB"),
    ],
)
def test_illegal_cast_does_not_consume_resources(obj, pool):
    original = start(objects={"x": obj}, pool=pool)
    with pytest.raises(ValueError):
        cast(original, 0, sacrifices=("x",))
    assert original.board.objects == {"x": obj} and original.board.pool == pool
    assert original.hand == (DISPUTE,) and not original.graveyard


def test_restricted_mana_and_single_artifact_creature():
    servo = permanent("Token Artifact Creature", toughness=1)
    blocked = start(objects={"s": servo}, pool="B", restricted=(("C", Spending(("creature",))),))
    with pytest.raises(ValueError):
        cast(blocked, 0, sacrifices=("s",))
    valid = start(objects={"s": servo}, pool="B", restricted=(("C", Spending(("instant",))),))
    pending, _ = cast(valid, 0, sacrifices=("s",))
    assert not pending.board.restricted and not pending.graveyard
    with pytest.raises(ValueError):
        cast(valid, 0, sacrifices=("s", "s"))


def test_two_distinct_creatures_and_two_death_listeners():
    second = permanent(
        "Artifact — Equipment", "Whenever equipped creature dies, draw a card.", attached_to="y"
    )
    state = start((PAIR,), {"x": BODY, "y": BODY, "one": GEAR, "two": second})
    for ids in [("x",), ("x", "x"), ("x", "two")]:
        with pytest.raises(ValueError):
            cast(state, 0, sacrifices=ids, sorcery_window=True)
    with pytest.raises(ValueError):
        cast(state, 0, sacrifices=("x", "y"))
    result, _ = cast(state, 0, sacrifices=("x", "y"), sorcery_window=True)
    assert result.stack == (PAIR, Draw(2), Draw(1))
    for _ in range(3):
        result, _ = resolve(result)
    assert result.hand == LIBRARY[:6]


def test_discard_is_exclusive_and_cannot_use_spell_itself():
    state = start((LIBRARY[0], CHOICE), {"a": ROCK})
    for kwargs in [{}, {"discard": 1}, {"discard": 2}, {"discard": 0, "sacrifices": ("a",)}]:
        with pytest.raises(ValueError):
            cast(state, 1, **kwargs)
    paid, _ = cast(state, 1, discard=0)
    assert counter(paid, 0).graveyard == (LIBRARY[0], CHOICE)
    assert "a" in paid.board.objects and not paid.hand
    alt, _ = cast(state, 1, sacrifices=("a",))
    assert alt.hand == (LIBRARY[0],) and alt.graveyard == (ROCK.face,)


def test_tokens_are_distinct_and_can_pay_on_entry_turn():
    producer = spell("Create two 1/1 white Soldier creature tokens.", "{1}{W}")
    state = start((producer, PAIR), {}, pool="CWCB")
    pending, _ = cast(state, 0)
    with pytest.raises(ValueError):
        cast(pending, 0, sacrifices=("a", "b"), sorcery_window=True)
    made, _ = resolve(pending)
    assert len(made.board.objects) == 2 and all(o.sick for o in made.board.objects.values())
    paid, _ = cast(made, 0, sacrifices=tuple(made.board.objects), sorcery_window=True)
    assert not paid.board.objects and paid.graveyard == (producer,)


def test_mandatory_discard_two_treasures_and_no_overdraw_replay():
    draw = spell(COST + "discard a card.\nDraw two cards and create two Treasure tokens.")
    original = State(Board({}, pool="CB"), (draw, LIBRARY[1]), LIBRARY[:1])
    with pytest.raises(ValueError):
        cast(original, 0)
    pending, _ = cast(original, 0, discard=1)
    result, _ = resolve(pending)
    assert result.lost and result.hand == LIBRARY[:1] and result.board.draws == 1
    assert len(result.board.objects) == 2
    with pytest.raises(ValueError):
        use_permanent(result, "token-1", 0, color="B")


@pytest.mark.parametrize(
    "text",
    [
        COST + "sacrifice a creature with flying.\nDraw two cards.",
        COST + "sacrifice an artifact and a creature.\nDraw two cards.",
        "Draw two cards. If you do, discard a card.",
        "Draw two cards and create a Treasure token. You lose 2 life.",
        "Draw two cards.\nFlashback {3}{B}",
        "Draw two cards and create a Map token.",
        "Target player draws two cards.",
    ],
)
def test_unsupported_text_is_not_partially_executed(text):
    assert spell(text) is None


@pytest.mark.parametrize("pool,reserve", [("BBRCC", False), ("BBRGU", True)])
def test_afflict_preserves_dreadbore_mana(pool, reserve):
    afflict = spell("Target creature gets -1/-1 until end of turn.\nDraw a card.", "{2}{B}")
    dreadbore = spell("Destroy target creature or planeswalker.", "{B}{R}", kind="Sorcery")
    original = start(
        cards=(afflict, dreadbore),
        objects={"x": BODY, "jace": permanent("Legendary Planeswalker — Jace")},
        pool=pool,
    )
    future = (ManaPayment("{B}{R}", frozenset({"sorcery"})),) if reserve else ()
    now, _ = cast(original, 0, target="x", reserve_for=future)
    now, _ = resolve(now)
    now, _ = cast(now, 0, target="jace", sorcery_window=True)
    now, _ = resolve(now)
    assert not now.board.pool and "jace" not in now.board.objects
    assert original.board.pool == pool


@pytest.mark.parametrize("exile", [False, True])
def test_mana_ability_pays_immediately_but_equipment_draw_is_a_trigger(exile):
    altar = permanent("Artifact", "Sacrifice a creature: Add {C}{C}.")
    start_state = start(cards=(), objects={"x": BODY, "gear": GEAR, "altar": altar},
                        pool="", exile_instead=exile)
    pending, events = use_permanent(start_state, "altar", 0, sacrifice="x")
    assert pending.board.pool == "CC" and "x" not in pending.board.objects
    assert pending.library == LIBRARY and pending.board.draws == 0
    assert pending.board.objects["gear"].attached_to is None
    if exile:
        assert pending.exile == (BODY.face,) and not pending.stack and "trigger" not in events
    else:
        assert pending.graveyard == (BODY.face,) and pending.stack == (Draw(2),)
        after, events = resolve(pending)
        assert events == ("resolve_trigger", "draw")
        assert after.hand == LIBRARY[:2] and after.board.draws == 2


def test_sacrifice_trigger_resolves_before_activated_draw():
    outlet = permanent("Artifact", "{1}, Sacrifice a creature: Draw a card.")
    original = start(cards=(), objects={"x": BODY, "gear": GEAR, "outlet": outlet}, pool="C")
    pending, events = use_permanent(original, "outlet", 0, sacrifice="x")
    assert events[-2:] == ("activate", "trigger")
    assert pending.stack[-1] == Draw(2) and len(pending.stack) == 2
    assert pending.library == LIBRARY and not pending.board.pool
    after_trigger, events = resolve(pending)
    assert events == ("resolve_trigger", "draw") and after_trigger.hand == LIBRARY[:2]
    after_outlet, events = resolve(after_trigger)
    assert events == ("resolve_ability", "draw") and after_outlet.hand == LIBRARY[:3]
