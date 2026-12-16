"""Small single-controller spell stack. The caller chooses actions and passes priority."""

from dataclasses import dataclass, replace

from app.card_intel.mechanics import Draw, Face
from app.card_intel.spells import Create, Spell

from .mechanics_lab import Board, activate, check_toughness, depart, enter, pay_printed_mana

Card = Spell | Face


@dataclass(frozen=True)
class State:
    board: Board
    hand: tuple[Card, ...]
    library: tuple[Card, ...]  # top first
    stack: tuple[Spell | Draw, ...] = ()  # top last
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
) -> tuple[State, tuple[str, ...]]:
    """Commit a spell and its costs together, before resolving any draw or token creation."""
    if state.lost or not 0 <= index < len(state.hand):
        raise ValueError("No cast available")
    spell = state.hand[index]
    if not isinstance(spell, Spell):
        raise ValueError("Unsupported spell")
    if spell.face.type_line == "Sorcery" and (state.stack or not sorcery_window):
        raise ValueError("Sorcery requires a main phase and empty stack")
    board = state.board
    if any(p.face.unknown for p in board.objects.values()):
        raise ValueError("Unmodeled board text")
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
    paid = pay_printed_mana(board, spell.face)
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
        stack=state.stack + (spell,) + triggers,
    ), tuple(events)


def counter(state: State, index: int) -> State:
    """An external counter has resolved against this spell. Its independent triggers remain."""
    if state.lost or not 0 <= index < len(state.stack) or not isinstance(state.stack[index], Spell):
        raise ValueError("Expected a spell on the stack")
    return replace(
        state,
        stack=state.stack[:index] + state.stack[index + 1 :],
        graveyard=state.graveyard + (state.stack[index],),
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


def resolve(state: State) -> tuple[State, tuple[str, ...]]:
    if state.lost or not state.stack:
        raise ValueError("No resolution available")
    item = state.stack[-1]
    result = replace(state, stack=state.stack[:-1])
    if isinstance(item, Draw):
        return _draw(result, item.count), ("resolve_trigger", "draw")
    events = ["resolve_spell"]
    for action in item.effects:
        if isinstance(action, Draw):
            result = _draw(result, action.count)
            events.append("draw")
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
    return replace(result, graveyard=result.graveyard + (item,)), tuple(events)


def use_permanent(state: State, source: str, index: int, **kwargs) -> tuple[State, tuple[str, ...]]:
    """Bridge the lab's atomic permanent actions to zones between spell sequences."""
    if state.lost or state.stack:
        raise ValueError("Isolated activation requires an empty stack")
    updated, events = activate(state.board, source, index, **kwargs)
    count = updated.draws - state.board.draws
    result = _leave(state, replace(updated, draws=state.board.draws))
    return _draw(result, count), events
