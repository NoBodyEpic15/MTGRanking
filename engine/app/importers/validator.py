"""Commander (EDH) legality validation: 100 cards, banlist, color identity, singleton, partners."""

from __future__ import annotations

import re
from collections.abc import Sequence

from app.card_intel.scryfall_parser import normalize_card_name
from app.importers.models import ImportIssue, LegalityReport, ResolvedDeckCard

WUBRG_ORDER: tuple[str, ...] = ("W", "U", "B", "R", "G")
_WORD_RE = re.compile(r"[a-z]+")
_PARTNER_WITH_RE = re.compile(r"partner with\s+([^\n(.;]+)", re.IGNORECASE)
_COPY_LIMIT_RE = re.compile(
    r"a deck can have up to ([a-z0-9-]+) cards named",
    re.IGNORECASE,
)

_NUMBER_WORDS: dict[str, int] = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
}

_FALLBACK_BASIC_LANDS: frozenset[str] = frozenset(
    {
        "plains",
        "island",
        "swamp",
        "mountain",
        "forest",
        "wastes",
        "snow-covered plains",
        "snow-covered island",
        "snow-covered swamp",
        "snow-covered mountain",
        "snow-covered forest",
        "snow-covered wastes",
    }
)


def _front_type_line(card: ResolvedDeckCard) -> str:
    if card.card_faces and isinstance(card.card_faces[0], dict):
        face_type = str(card.card_faces[0].get("type_line") or "").strip()
        if face_type:
            return face_type
    return card.type_line.split("//", 1)[0].strip()


def _front_type_words(card: ResolvedDeckCard) -> set[str]:
    front_type = _front_type_line(card).lower()
    supertypes_and_types = front_type.split("—", 1)[0]
    return set(_WORD_RE.findall(supertypes_and_types))


def _front_subtypes(card: ResolvedDeckCard) -> set[str]:
    front_type = _front_type_line(card).lower()
    if "—" not in front_type:
        return set()
    subtypes_part = front_type.split("—", 1)[1]
    return set(_WORD_RE.findall(subtypes_part))


def _is_basic_land(card: ResolvedDeckCard) -> bool:
    if card.resolved:
        words = _front_type_words(card)
        return "basic" in words and "land" in words
    return normalize_card_name(card.input_name) in _FALLBACK_BASIC_LANDS


def _copy_limit(card: ResolvedDeckCard) -> int | None:
    """Return None for unlimited copies, int for capped exceptions, or 1 for singleton."""
    if _is_basic_land(card):
        return None
    if not card.resolved:
        return 1

    text = card.oracle_text.lower()
    if "a deck can have any number of cards named" in text:
        return None

    match = _COPY_LIMIT_RE.search(text)
    if match:
        token = match.group(1).strip().lower()
        if token.isdigit():
            return int(token)
        if token in _NUMBER_WORDS:
            return _NUMBER_WORDS[token]
    return 1


def is_legal_solo_commander(card: ResolvedDeckCard) -> bool:
    """Return True if a resolved card can legally serve as a solo Commander."""
    if not card.resolved:
        return True
    words = _front_type_words(card)
    if "legendary" in words and bool(words & {"creature", "vehicle", "spacecraft"}):
        return True
    text = card.oracle_text.lower()
    if "can be your commander" in text:
        return True
    if "isn't on the battlefield, it's a" in text and "creature" in text:
        return True
    return False


def _keywords_lower(card: ResolvedDeckCard) -> set[str]:
    return {kw.strip().lower() for kw in card.keywords if kw.strip()}


def _has_generic_partner(card: ResolvedDeckCard) -> bool:
    kws = _keywords_lower(card)
    text = card.oracle_text.lower()
    if "partner with " in text:
        return False
    if "partner" in kws:
        return True
    return re.search(r"(?m)^partner\b", text) is not None


def _partner_with_target(card: ResolvedDeckCard) -> str | None:
    match = _PARTNER_WITH_RE.search(card.oracle_text)
    if not match:
        return None
    return normalize_card_name(match.group(1))


def _matches_card_name(card: ResolvedDeckCard, target_norm: str) -> bool:
    candidates = [card.name or card.input_name]
    if card.front_face_name:
        candidates.append(card.front_face_name)
    for cand in candidates:
        if normalize_card_name(cand) == target_norm:
            return True
    return False


def _has_friends_forever(card: ResolvedDeckCard) -> bool:
    return (
        "friends forever" in _keywords_lower(card)
        or "friends forever" in card.oracle_text.lower()
    )


def _is_choose_a_background(card: ResolvedDeckCard) -> bool:
    return (
        "choose a background" in _keywords_lower(card)
        or "choose a background" in card.oracle_text.lower()
    )


def _is_background_enchantment(card: ResolvedDeckCard) -> bool:
    return (
        "legendary" in _front_type_words(card)
        and "enchantment" in _front_type_words(card)
        and "background" in _front_subtypes(card)
    )


def _is_doctors_companion(card: ResolvedDeckCard) -> bool:
    return (
        "doctor's companion" in _keywords_lower(card)
        or "doctor's companion" in card.oracle_text.lower()
    )


def _is_time_lord_doctor(card: ResolvedDeckCard) -> bool:
    words = _front_type_words(card)
    subtypes = _front_subtypes(card)
    return (
        "legendary" in words
        and "creature" in words
        and "time" in subtypes
        and "lord" in subtypes
        and "doctor" in subtypes
    )


def is_valid_commander_pair(cmd_a: ResolvedDeckCard, cmd_b: ResolvedDeckCard) -> bool:
    """Return True if two resolved commanders form a legal Commander pairing."""
    if not cmd_a.resolved or not cmd_b.resolved:
        return True

    if _has_generic_partner(cmd_a) and _has_generic_partner(cmd_b):
        return True

    target_a = _partner_with_target(cmd_a)
    target_b = _partner_with_target(cmd_b)
    if (
        target_a
        and target_b
        and _matches_card_name(cmd_b, target_a)
        and _matches_card_name(cmd_a, target_b)
    ):
        return True

    if _has_friends_forever(cmd_a) and _has_friends_forever(cmd_b):
        return True

    if (
        _is_choose_a_background(cmd_a)
        and is_legal_solo_commander(cmd_a)
        and _is_background_enchantment(cmd_b)
    ) or (
        _is_choose_a_background(cmd_b)
        and is_legal_solo_commander(cmd_b)
        and _is_background_enchantment(cmd_a)
    ):
        return True

    if (
        _is_doctors_companion(cmd_a)
        and is_legal_solo_commander(cmd_a)
        and _is_time_lord_doctor(cmd_b)
    ) or (
        _is_doctors_companion(cmd_b)
        and is_legal_solo_commander(cmd_b)
        and _is_time_lord_doctor(cmd_a)
    ):
        return True

    return False


def _ordered_color_identity(colors: set[str]) -> list[str]:
    ordered = [c for c in WUBRG_ORDER if c in colors]
    extras = sorted(c for c in colors if c not in WUBRG_ORDER)
    return ordered + extras


def validate_commander_deck(
    commanders: Sequence[ResolvedDeckCard],
    mainboard: Sequence[ResolvedDeckCard],
    existing_warnings: Sequence[ImportIssue] = (),
) -> LegalityReport:
    """Validate Commander deck construction rules without failing on incomplete drafts."""
    errors: list[ImportIssue] = []
    warnings: list[ImportIssue] = list(existing_warnings)

    commander_count = sum(c.quantity for c in commanders)
    mainboard_count = sum(c.quantity for c in mainboard)
    total_cards = commander_count + mainboard_count

    # 1. Commander slot rules
    if commander_count == 0:
        errors.append(
            ImportIssue(
                code="MISSING_COMMANDER",
                severity="error",
                message="No commander detected. Assign at least one commander.",
            )
        )
    elif commander_count > 2:
        errors.append(
            ImportIssue(
                code="TOO_MANY_COMMANDERS",
                severity="error",
                message=f"Found {commander_count} commanders; Commander allows at most 2.",
            )
        )
    elif commander_count == 1:
        cmd = commanders[0]
        if cmd.resolved and not is_legal_solo_commander(cmd):
            errors.append(
                ImportIssue(
                    code="ILLEGAL_COMMANDER",
                    severity="error",
                    message=(
                        f"'{cmd.name or cmd.input_name}' cannot legally be a Commander."
                    ),
                    card_name=cmd.name or cmd.input_name,
                )
            )
    else:
        # Exactly 2 commander slots
        if len(commanders) == 1:
            cmd_name = commanders[0].name or commanders[0].input_name
            errors.append(
                ImportIssue(
                    code="INVALID_PARTNER_PAIRING",
                    severity="error",
                    message=f"Cannot run 2 copies of '{cmd_name}' as commanders.",
                    card_name=cmd_name,
                )
            )
        elif not is_valid_commander_pair(commanders[0], commanders[1]):
            name_a = commanders[0].name or commanders[0].input_name
            name_b = commanders[1].name or commanders[1].input_name
            errors.append(
                ImportIssue(
                    code="INVALID_PARTNER_PAIRING",
                    severity="error",
                    message=(
                        f"'{name_a}' and '{name_b}' are not a legal Partner / Background / "
                        "Doctor's Companion pairing."
                    ),
                )
            )

    # 2. Deck size check (100 total cards)
    if total_cards != 100:
        errors.append(
            ImportIssue(
                code="INVALID_DECK_SIZE",
                severity="error",
                message=(
                    f"Commander decks must contain exactly 100 cards "
                    f"(found {total_cards}: {commander_count} commander + {mainboard_count} deck)."
                ),
            )
        )

    # 3. Color identity from commanders
    resolved_commanders = [c for c in commanders if c.resolved]
    cmd_color_set: set[str] = set()
    for cmd in resolved_commanders:
        cmd_color_set.update(cmd.color_identity)
    deck_color_identity = _ordered_color_identity(cmd_color_set)

    # 4. Banlist, format legality, and color identity per card
    all_cards = [*commanders, *mainboard]
    for card in all_cards:
        display_name = card.name or card.input_name
        if not card.resolved:
            warnings.append(
                ImportIssue(
                    code="UNRESOLVED_CARD",
                    severity="warning",
                    message=(
                        f"'{display_name}' was not found in the local card catalog; "
                        "legality and color identity checks were skipped for this card."
                    ),
                    card_name=display_name,
                )
            )
            continue

        legality = card.legalities.get("commander")
        if legality == "banned":
            errors.append(
                ImportIssue(
                    code="BANNED_CARD",
                    severity="error",
                    message=f"'{display_name}' is banned in Commander.",
                    card_name=display_name,
                )
            )
        elif legality == "not_legal":
            errors.append(
                ImportIssue(
                    code="NOT_LEGAL_IN_COMMANDER",
                    severity="error",
                    message=f"'{display_name}' is not legal in Commander.",
                    card_name=display_name,
                )
            )

        if resolved_commanders:
            outside_colors = sorted(set(card.color_identity) - cmd_color_set)
            if outside_colors:
                errors.append(
                    ImportIssue(
                        code="COLOR_IDENTITY_VIOLATION",
                        severity="error",
                        message=(
                            f"'{display_name}' has color identity {outside_colors} outside "
                            f"the commander's identity ({deck_color_identity or ['Colorless']})."
                        ),
                        card_name=display_name,
                    )
                )

    # 5. Singleton rule and copy-limit exceptions across commander + mainboard
    grouped_qty: dict[str, tuple[int, ResolvedDeckCard]] = {}
    for card in all_cards:
        key = (
            f"oid:{card.oracle_id}"
            if card.resolved and card.oracle_id
            else f"raw:{normalize_card_name(card.input_name)}"
        )
        prev_qty, sample = grouped_qty.get(key, (0, card))
        grouped_qty[key] = (prev_qty + card.quantity, sample)

    for total_qty, sample in grouped_qty.values():
        if total_qty <= 1:
            continue
        limit = _copy_limit(sample)
        if limit is None:
            continue
        display_name = sample.name or sample.input_name
        if limit == 1:
            errors.append(
                ImportIssue(
                    code="SINGLETON_VIOLATION",
                    severity="error",
                    message=(
                        f"'{display_name}' appears {total_qty} times "
                        "(Commander is a singleton format)."
                    ),
                    card_name=display_name,
                )
            )
        elif total_qty > limit:
            errors.append(
                ImportIssue(
                    code="COPY_LIMIT_EXCEEDED",
                    severity="error",
                    message=(
                        f"'{display_name}' allows at most {limit} copies, "
                        f"but found {total_qty}."
                    ),
                    card_name=display_name,
                )
            )

    return LegalityReport(
        is_legal=len(errors) == 0,
        total_cards=total_cards,
        commander_count=commander_count,
        mainboard_count=mainboard_count,
        color_identity=deck_color_identity,
        errors=errors,
        warnings=warnings,
    )
