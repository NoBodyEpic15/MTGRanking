"""One controller, explicit actions, resolved in isolation. No dashboard dependency."""

import re
from collections import deque
from dataclasses import dataclass, field, replace

from app.card_intel.mechanics import COLORS, MANA, Attach, Draw, Face, Mana, Modifier, Spending
from app.card_intel.targeting import PERMANENTS


@dataclass(frozen=True)
class Permanent:
    face: Face
    # Current toughness before any Equipment in this board. Includes external buffs.
    toughness: int | None = None
    tapped: bool = False
    sick: bool = False
    attached_to: str | None = None
    sacrificable: bool = True
    temporary: Modifier = Modifier(0, 0)
    # dataclasses.replace preserves identity across changes to the same permanent.
    incarnation: object = field(default_factory=object, repr=False, compare=False)

    @property
    def kinds(self):
        return set(self.face.type_line.lower().partition("—")[0].split())


@dataclass(frozen=True)
class Board:
    objects: dict[str, Permanent]
    pool: str = ""
    identity: str = ""
    draws: int = 0
    exile_instead: bool = False
    restricted: tuple[tuple[str, Spending], ...] = ()


def enter(board: Board, uid: str, face: Face, *, toughness: int | None = None) -> Board:
    """Place an already resolved permanent. No casting cost or land-drop checks."""
    if uid in board.objects or face.blocking_text:
        raise ValueError("Duplicate ID or unmodeled text")
    obj = Permanent(face, toughness, tapped=any(a.kind == "entry" for a in face.abilities))
    if not obj.kinds.intersection(PERMANENTS):
        raise ValueError("Expected permanent")
    if "creature" in obj.kinds:
        if toughness is None or toughness <= 0:
            raise ValueError("Creature needs a known positive toughness")
        obj = replace(obj, sick=True)
    return replace(board, objects={**board.objects, uid: obj})


def next_turn(board: Board) -> Board:
    """Advance to next own untap with no intervening effects or floating mana."""
    if any(p.temporary != Modifier(0, 0) for p in board.objects.values()):
        raise ValueError("Run spell lab cleanup before advancing")
    return replace(
        board,
        pool="",
        restricted=(),
        objects={uid: replace(p, tapped=False, sick=False) for uid, p in board.objects.items()},
    )


@dataclass(frozen=True)
class ManaPayment:
    cost: str
    kinds: frozenset[str]
    activation: bool = False


def _assign_mana(options: list[list[int]], pips: list[str]) -> dict[int, int]:
    """Find a complete matching between payable cost slots and available mana units."""
    by_slot: dict[int, int] = {}
    by_unit: dict[int, int] = {}
    for first in range(len(options)):
        nearby = deque([first])
        from_slot: dict[int, int] = {}
        free = None
        while nearby and free is None:
            slot = nearby.popleft()
            for unit in options[slot]:
                if unit in from_slot:
                    continue
                from_slot[unit] = slot
                if unit not in by_unit:
                    free = unit
                    break
                nearby.append(by_unit[unit])
        if free is None:
            if pips[first]:
                raise ValueError("Missing required mana type")
            raise ValueError("Insufficient generic mana")
        # Follow the alternating path to reassociate earlier slots as needed.
        while free is not None:
            slot = from_slot[free]
            previous = by_slot.get(slot)
            by_slot[slot] = free
            by_unit[free] = slot
            free = previous
    return by_slot


def _pay(
    board: Board,
    cost: str,
    kinds: set[str],
    *,
    activation: bool,
    reserve_for: tuple[ManaPayment, ...] = (),
) -> Board:
    """Pay the current cost while preserving a feasible allocation to explicit future costs.

    Planning uses the current pool only. It never grants permission to cast a spell,
    activate an ability, or spend hypothetical mana generated later.
    """
    if any(p.face.blocking_text for p in board.objects.values()):
        raise ValueError("Unmodeled board text")
    units = list(board.restricted) + [(unit, None) for unit in board.pool]
    if any(len(unit) != 1 or unit not in COLORS + "C" for unit, _ in units):
        raise ValueError("Unrecognized mana unit")
    slots = []
    for step, payment in enumerate((ManaPayment(cost, frozenset(kinds), activation), *reserve_for)):
        if payment.cost and not re.fullmatch(MANA, payment.cost):
            raise ValueError("Unsupported mana cost")
        pips = re.findall(r"\{([^}]+)\}", payment.cost)
        colored = [pip for pip in pips if not pip.isdigit()]
        generic = sum(int(pip) for pip in pips if pip.isdigit())
        eligible = [
            i
            for i, (_, rule) in enumerate(units)
            if rule is None or rule.permits(payment.kinds, activation=payment.activation)
        ]
        for pip in colored:
            slots.append((step, pip, [i for i in eligible if units[i][0] == pip]))
        if generic:
            generic_order = sorted(
                eligible, key=lambda i: (units[i][1] is None, units[i][0] != "C")
            )
            slots.extend((step, "", generic_order) for _ in range(generic))
    slots.sort(key=lambda slot: not slot[1])
    assignments = _assign_mana([slot[2] for slot in slots], [slot[1] for slot in slots])
    paid_now = {unit for slot, unit in assignments.items() if slots[slot][0] == 0}
    left = [pair for i, pair in enumerate(units) if i not in paid_now]
    return replace(
        board,
        pool="".join(unit for unit, rule in left if rule is None),
        restricted=tuple((unit, rule) for unit, rule in left if rule is not None),
    )


def pay(pool: str, cost: str) -> str:
    return _pay(Board({}, pool=pool), cost, set(), activation=False).pool


def pay_printed_mana(
    board: Board, spell: Face, *, reserve_for: tuple[ManaPayment, ...] = ()
) -> Board:
    """Pay printed mana for a fully described face, without casting it."""
    kinds = set(spell.type_line.lower().partition("—")[0].split())
    if not spell.mana_cost or "land" in kinds or not kinds:
        raise ValueError("Expected spell with a printed cost")
    if spell.unknown:
        raise ValueError("Unmodeled spell text")
    return _pay(board, spell.mana_cost, kinds, activation=False, reserve_for=reserve_for)


def generated(effect: Mana, identity: str, color: str | None) -> str:
    if effect.restriction == "fixed":
        if color is not None:
            raise ValueError("Fixed mana output")
        return effect.symbols
    choices = set(effect.symbols) if effect.restriction == "choose_one" else set(COLORS)
    if effect.restriction == "identity":
        choices.intersection_update(identity.upper())
    if not choices and color is None:
        return ""
    if color not in choices:
        raise ValueError("Choose one permitted color")
    return color


def depart(objects, leaving, exile, events, pending, *, bounce=False):
    """Update an action's private copy using attachments from before simultaneous departures."""
    before = tuple(objects.items())
    for uid in leaving:
        dying = objects.pop(uid)
        death = "creature" in dying.kinds and not (exile or bounce)
        destination = "exile" if exile else "dies" if death else "graveyard"
        events.append("hand" if bounce else destination)
        for key, equipment in before:
            if equipment.attached_to == uid:
                if death:
                    pending.extend(
                        a.effect.count
                        for a in equipment.face.abilities
                        if a.kind == "equipped_dies"
                    )
                if key in objects:
                    objects[key] = replace(objects[key], attached_to=None)


def check_toughness(board, objects, events, pending):
    for uid, permanent in list(objects.items()):
        if "creature" not in permanent.kinds:
            continue
        if permanent.toughness is None or permanent.toughness <= 0:
            raise ValueError("Expected known positive base toughness")
        modifier = sum(
            a.effect.toughness
            for p in objects.values()
            if p.attached_to == uid
            for a in p.face.abilities
            if isinstance(a.effect, Modifier)
        )
        if permanent.toughness + modifier + permanent.temporary.toughness <= 0:
            events.append("zero_toughness")
            depart(objects, (uid,), board.exile_instead, events, pending)


@dataclass(frozen=True)
class Activation:
    board: Board
    events: tuple[str, ...]
    triggers: tuple[Draw, ...]
    effect: Draw | None


def apply_activation(
    board: Board,
    source: str,
    index: int,
    *,
    target: str | None = None,
    sacrifice: str | None = None,
    color: str | None = None,
    sorcery_window: bool = False,
    reserve_for: tuple[ManaPayment, ...] = (),
) -> Activation:
    """Apply costs, mana and resolved equipment effects. Expose pending draw effects."""
    objects = board.objects.copy()
    if any(p.face.blocking_text for p in objects.values()):
        raise ValueError("Unmodeled board text")
    if source not in objects or not 0 <= index < len(objects[source].face.abilities):
        raise ValueError("Unknown source or ability")
    obj = objects[source]
    rule = obj.face.abilities[index]
    if rule.kind not in {"activate", "equip"}:
        raise ValueError("Not an activated ability")
    cost, effect = rule.cost, rule.effect
    if cost.tap and (obj.tapped or ("creature" in obj.kinds and obj.sick)):
        raise ValueError("Cannot tap this source")
    if cost.choice:
        eligible = {uid: p.kinds for uid, p in objects.items() if p.sacrificable}
        if sacrifice not in cost.choice.candidates(eligible, source_id=source):
            raise ValueError("Missing or illegal sacrifice")
    elif sacrifice is not None:
        raise ValueError("Unexpected sacrifice")
    if cost.sacrifice_self:
        if not obj.sacrificable:
            raise ValueError("Cannot sacrifice source")
        sacrifice = source
    if not isinstance(effect, Mana) and color is not None:
        raise ValueError("Unexpected color")
    if not isinstance(effect, Attach) and target is not None:
        raise ValueError("Unexpected target")
    paid = _pay(board, cost.mana, obj.kinds, activation=True, reserve_for=reserve_for)
    events = []
    if cost.tap:
        objects[source] = replace(obj, tapped=True)
        events.append("tap")
    if isinstance(effect, Attach):
        if (
            not sorcery_window
            or target not in objects
            or target == source
            or "creature" not in objects[target].kinds
            or "creature" in obj.kinds
        ):
            raise ValueError("Equip requires a controlled creature at sorcery timing")
        objects[source] = replace(obj, attached_to=target)
        events.append("equip")

    pending = []
    if sacrifice is not None:
        events.append("sacrifice")
        depart(objects, (sacrifice,), board.exile_instead, events, pending)
    if isinstance(effect, Mana):
        produced = generated(effect, board.identity, color)
        if effect.spending:
            paid = replace(
                paid, restricted=paid.restricted + tuple((u, effect.spending) for u in produced)
            )
        else:
            paid = replace(paid, pool=paid.pool + produced)
        events.append("add:" + produced)
    check_toughness(board, objects, events, pending)
    return Activation(
        replace(paid, objects=objects),
        tuple(events),
        tuple(Draw(count) for count in pending),
        effect if isinstance(effect, Draw) else None,
    )


def activate(board: Board, source: str, index: int, **kwargs) -> tuple[Board, tuple[str, ...]]:
    """Resolve the action and draws in the standalone, atomic lab."""
    action = apply_activation(board, source, index, **kwargs)
    draws = action.triggers + ((action.effect,) if action.effect is not None else ())
    total = action.board.draws + sum(effect.count for effect in draws)
    return replace(action.board, draws=total), action.events + ("draw",) * len(draws)
