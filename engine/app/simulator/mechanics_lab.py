"""One controller, explicit actions, resolved in isolation. No dashboard dependency."""

import re
from dataclasses import dataclass, field, replace

from app.card_intel.mechanics import COLORS, MANA, Attach, Draw, Face, Mana, Modifier, Spending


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
    if uid in board.objects or face.unknown:
        raise ValueError("Duplicate ID or unmodeled text")
    obj = Permanent(face, toughness, tapped=any(a.kind == "entry" for a in face.abilities))
    if not obj.kinds.intersection({"artifact", "creature", "land", "enchantment"}):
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


def _pay(board: Board, cost: str, kinds: set[str], *, activation: bool) -> Board:
    """Only eligible units can cover generic costs. Prefer restricted units on ties."""
    if cost and not re.fullmatch(MANA, cost):
        raise ValueError("Unsupported mana cost")
    eligible = []
    locked = []
    for unit, rule in board.restricted:
        group = eligible if rule.permits(kinds, activation=activation) else locked
        group.append((unit, rule))
    eligible.extend((unit, None) for unit in board.pool)
    if any(len(u) != 1 or u not in COLORS + "C" for u, _ in eligible):
        raise ValueError("Unrecognized mana unit")
    generic = 0
    for pip in re.findall(r"\{([^}]+)\}", cost):
        if pip.isdigit():
            generic += int(pip)
            continue
        for i, (unit, _) in enumerate(eligible):
            if unit == pip:
                eligible.pop(i)
                break
        else:
            raise ValueError("Missing required mana type")
    if len(eligible) < generic:
        raise ValueError("Insufficient generic mana")
    rest = eligible[generic:]
    return replace(
        board,
        pool="".join(u for u, r in rest if r is None),
        restricted=tuple(locked + [pair for pair in rest if pair[1] is not None]),
    )


def pay(pool: str, cost: str) -> str:
    return _pay(Board({}, pool=pool), cost, set(), activation=False).pool


def pay_printed_mana(board: Board, spell: Face) -> Board:
    """Pay only the printed mana component. No assertion about cast legality."""
    kinds = set(spell.type_line.lower().partition("—")[0].split())
    if not spell.mana_cost or "land" in kinds or not kinds:
        raise ValueError("Expected spell with a printed cost")
    return _pay(board, spell.mana_cost, kinds, activation=False)


def generated(effect: Mana, identity: str, color: str | None) -> str:
    if effect.restriction == "fixed":
        if color is not None:
            raise ValueError("Fixed mana output")
        return effect.symbols
    choices = set(effect.symbols) if effect.restriction == "choose_one" else set(COLORS)
    if effect.restriction == "identity":
        choices.intersection_update(identity)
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
                    objects[key] = replace(equipment, attached_to=None)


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


def activate(
    board: Board,
    source: str,
    index: int,
    *,
    target: str | None = None,
    sacrifice: str | None = None,
    color: str | None = None,
    sorcery_window: bool = False,
) -> tuple[Board, tuple[str, ...]]:
    """All objects controlled by pilot. A rejected action never changes the input."""
    objects = board.objects.copy()
    if any(p.face.unknown for p in objects.values()):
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
    paid = _pay(board, cost.mana, obj.kinds, activation=True)
    events = []
    draws = board.draws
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
    if isinstance(effect, Draw):
        pending.append(effect.count)
    for count in pending:
        draws += count
        events.append("draw")
    return replace(paid, objects=objects, draws=draws), tuple(events)
