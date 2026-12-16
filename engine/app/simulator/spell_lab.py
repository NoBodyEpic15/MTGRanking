"""Small single-controller spell stack. The caller chooses actions and passes priority."""

from dataclasses import dataclass, replace

from app.card_intel.mechanics import Draw, Face, Modifier
from app.card_intel.spells import Create, Spell
from app.card_intel.targeting import Move

from .mechanics_lab import (
    Board,
    ManaPayment,
    _pay,
    apply_activation,
    check_toughness,
    depart,
    enter,
)

Card = Spell | Face


@dataclass(frozen=True)
class Aimed:
    spell: Spell
    uid: str
    incarnation: object

    def legal(self, board: Board) -> bool:
        obj = board.objects.get(self.uid)
        return bool(
            obj
            and obj.incarnation is self.incarnation
            and self.spell.target.accepts(obj.kinds, controlled=True)
        )


@dataclass(frozen=True)
class ActivatedDraw:
    effect: Draw


@dataclass(frozen=True)
class State:
    board: Board
    hand: tuple[Card, ...]
    library: tuple[Card, ...]  # top first
    stack: tuple[Spell | Draw | Aimed | ActivatedDraw, ...] = ()  # top last
    graveyard: tuple[Card, ...] = ()
    exile: tuple[Face, ...] = ()
    serial: int = 0
    lost: bool = False


def _leave(state: State, updated: Board) -> State:
    removed = tuple(
        obj.face
        for uid, obj in state.board.objects.items()
        if uid not in updated.objects and "token" not in obj.kinds
    )
    if state.board.exile_instead:
        return replace(state, board=updated, exile=state.exile + removed)
    return replace(state, board=updated, graveyard=state.graveyard + removed)


def cast(
    state: State,
    index: int,
    *,
    sacrifices: tuple[str, ...] = (),
    discard: int | None = None,
    sorcery_window: bool = False,
    target: str | None = None,
    reserve_for: tuple[ManaPayment, ...] = (),
) -> tuple[State, tuple[str, ...]]:
    """Commit a spell and its costs together, before resolving any draw or token creation."""
    if state.lost or not 0 <= index < len(state.hand):
        raise ValueError("No cast available")
    spell = state.hand[index]
    if not isinstance(spell, Spell) or not spell.face.mana_cost:
        raise ValueError("Unsupported spell")
    if spell.face.type_line == "Sorcery" and (state.stack or not sorcery_window):
        raise ValueError("Sorcery requires a main phase and empty stack")
    board = state.board
    if any(p.face.blocking_text for p in board.objects.values()):
        raise ValueError("Unmodeled board text")
    pending_spell = spell
    if spell.target:
        if target not in board.objects:
            raise ValueError("Missing battlefield target")
        pending_spell = Aimed(spell, target, board.objects[target].incarnation)
        if not pending_spell.legal(board):
            raise ValueError("Illegal battlefield target")
    elif target is not None:
        raise ValueError("Unexpected target")
    if discard is not None:
        if not spell.discard_option or not 0 <= discard < len(state.hand) or discard == index:
            raise ValueError("Choose a different card to discard")
        if sacrifices:
            raise ValueError("Choose only one payment")
    elif spell.discard_option and not spell.quantity:
        raise ValueError("Discard required")
    elif len(sacrifices) != spell.quantity or len(set(sacrifices)) != len(sacrifices):
        raise ValueError("Wrong number of distinct sacrifices")
    if spell.sacrifice and sacrifices:
        available = {uid: p.kinds for uid, p in board.objects.items() if p.sacrificable}
        if not set(sacrifices) <= spell.sacrifice.candidates(available, source_id=""):
            raise ValueError("Illegal sacrifice")
    # compile_spell interpreted this text, including costs the Face parser does not model.
    paid = _pay(
        board,
        spell.face.mana_cost,
        {spell.face.type_line.lower()},
        activation=False,
        reserve_for=reserve_for,
    )
    objects = board.objects.copy()
    events = ["pay_mana"]
    pending = []
    if sacrifices:
        events.append("sacrifice")
        depart(objects, sacrifices, board.exile_instead, events, pending)
    check_toughness(board, objects, events, pending)
    after = _leave(state, replace(paid, objects=objects))
    if discard is not None:
        events.append("discard")
        after = replace(after, graveyard=after.graveyard + (state.hand[discard],))
    triggers = tuple(Draw(count) for count in pending)
    events.append("cast")
    events.extend("trigger" for _ in triggers)
    return replace(
        after,
        hand=tuple(c for i, c in enumerate(state.hand) if i not in (index, discard)),
        stack=state.stack + (pending_spell,) + triggers,
    ), tuple(events)


def counter(state: State, index: int) -> State:
    """An external counter has resolved against this spell. Its independent triggers remain."""
    if (
        state.lost
        or not 0 <= index < len(state.stack)
        or not isinstance(state.stack[index], (Spell, Aimed))
    ):
        raise ValueError("Expected a spell on the stack")
    item = state.stack[index]
    spell = item.spell if isinstance(item, Aimed) else item
    return replace(
        state,
        stack=state.stack[:index] + state.stack[index + 1 :],
        graveyard=state.graveyard + (spell,),
    )


def _draw(state: State, count: int) -> State:
    drawn = state.library[:count]
    return replace(
        state,
        library=state.library[count:],
        hand=state.hand + drawn,
        board=replace(state.board, draws=state.board.draws + len(drawn)),
        lost=state.lost or len(drawn) < count,
    )


def _move(state, uid, action, events, pending):
    objects = state.board.objects.copy()
    obj = objects[uid]
    bounce = action.operation == "return"
    exile = action.operation == "exile" or (state.board.exile_instead and not bounce)
    depart(objects, (uid,), exile, events, pending, bounce=bounce)
    updated = replace(state, board=replace(state.board, objects=objects))
    if "token" in obj.kinds:
        return updated
    if bounce:
        return replace(updated, hand=state.hand + (obj.face,))
    if exile:
        return replace(updated, exile=state.exile + (obj.face,))
    return replace(updated, graveyard=state.graveyard + (obj.face,))


def _settle(state, events, pending):
    objects = state.board.objects.copy()
    check_toughness(state.board, objects, events, pending)
    result = _leave(state, replace(state.board, objects=objects))
    events.extend("trigger" for _ in pending)
    return replace(result, stack=result.stack + tuple(Draw(n) for n in pending))


def cleanup(state: State) -> tuple[State, tuple[str, ...]]:
    """Expire simultaneous temporary modifiers before the next untap."""
    if state.stack or state.lost:
        raise ValueError("Cannot clean up with unresolved actions or after loss")
    objects = {k: replace(p, temporary=Modifier(0, 0)) for k, p in state.board.objects.items()}
    board = replace(state.board, objects=objects, pool="", restricted=())
    events = ["cleanup"]
    result = _settle(replace(state, board=board), events, [])
    return result, tuple(events)


def resolve(state: State) -> tuple[State, tuple[str, ...]]:
    if state.lost or not state.stack:
        raise ValueError("No resolution available")
    item = state.stack[-1]
    result = replace(state, stack=state.stack[:-1])
    if isinstance(item, Draw):
        return _draw(result, item.count), ("resolve_trigger", "draw")
    if isinstance(item, ActivatedDraw):
        return _draw(result, item.effect.count), ("resolve_ability", "draw")
    uid = None
    if isinstance(item, Aimed):
        if not item.legal(state.board):
            return replace(result, graveyard=result.graveyard + (item.spell,)), ("illegal_target",)
        uid = item.uid
        item = item.spell
    pending = []
    events = ["resolve_spell"]
    for action in item.effects:
        if isinstance(action, Draw):
            result = _draw(result, action.count)
            events.append("draw")
        elif isinstance(action, Move):
            result = _move(result, uid, action, events, pending)
        elif isinstance(action, Modifier):
            objects = result.board.objects.copy()
            p = objects[uid]
            bonus = Modifier(
                p.temporary.power + action.power, p.temporary.toughness + action.toughness
            )
            objects[uid] = replace(p, temporary=bonus)
            result = replace(result, board=replace(result.board, objects=objects))
            events.append("modify")
        elif isinstance(action, Create):
            for _ in range(action.count):
                serial = result.serial + 1
                while f"token-{serial}" in result.board.objects:
                    serial += 1
                board = enter(
                    result.board, f"token-{serial}", action.face, toughness=action.toughness
                )
                result = replace(result, board=board, serial=serial)
                events.append("create:" + action.face.name)
    # A failed draw loses the game at the next state-based check, after the spell finishes.
    result = replace(result, graveyard=result.graveyard + (item,))
    result = _settle(result, events, pending)
    return result, tuple(events)


def use_permanent(state: State, source: str, index: int, **kwargs) -> tuple[State, tuple[str, ...]]:
    """Run an isolated permanent action with its draw abilities left on the stack."""
    if state.lost or state.stack:
        raise ValueError("Isolated activation requires an empty stack")
    action = apply_activation(state.board, source, index, **kwargs)
    result = _leave(state, action.board)
    stack = (ActivatedDraw(action.effect),) if action.effect is not None else ()
    events = action.events + (("activate",) if stack else ()) + ("trigger",) * len(action.triggers)
    return replace(result, stack=stack + action.triggers), events
