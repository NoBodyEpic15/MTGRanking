"""Apply active Commander Lenses to compute eCMC, enablers, payoffs, and anti-synergies."""

from __future__ import annotations

import re
from collections.abc import Sequence

from app.importers.models import ResolvedDeckCard
from app.lenses.detector import detect_commander_lenses
from app.lenses.models import (
    ActiveLens,
    CardLensAdjustment,
    DeckLensEvaluation,
    LensRoleClassification,
    LensType,
)

_TYPE_WORD_RE = re.compile(r"[a-z]+")
_MANA_PIP_RE = re.compile(r"\{([WUBRG])\}", re.IGNORECASE)
_HYBRID_PIP_RE = re.compile(r"\{([WUBRG]/[WUBRG])\}", re.IGNORECASE)

_SYMMETRICAL_GY_HATE_NAMES: frozenset[str] = frozenset(
    {
        "rest in peace",
        "grafdigger's cage",
        "weathered runestone",
        "planar void",
        "ground seal",
        "soulless jailer",
        "relic of progenitus",
        "leyline of the void",  # handled explicitly below: one-sided!
    }
)

_ONE_SIDED_GY_HATE_NAMES: frozenset[str] = frozenset(
    {
        "leyline of the void",
        "bojuka bog",
        "dauthi voidwalker",
        "nihil spellbomb",
        "soul-guide lantern",
        "tormod's crypt",
        "unlicensed hearse",
        "lion sash",
    }
)


def _front_type_line(card: ResolvedDeckCard) -> str:
    if card.card_faces and isinstance(card.card_faces[0], dict):
        ft = str(card.card_faces[0].get("type_line") or "").strip()
        if ft:
            return ft
    return card.type_line.split("//", 1)[0].strip()


def _front_type_words(card: ResolvedDeckCard) -> set[str]:
    front = _front_type_line(card).lower().split("—", 1)[0]
    return set(_TYPE_WORD_RE.findall(front))


def _all_subtypes(card: ResolvedDeckCard) -> set[str]:
    subtypes: set[str] = set()
    for part in card.type_line.lower().split("//"):
        if "—" in part:
            subtypes.update(_TYPE_WORD_RE.findall(part.split("—", 1)[1]))
    return subtypes


def _is_land(card: ResolvedDeckCard) -> bool:
    return "land" in _front_type_words(card)


def _count_colored_pips(mana_cost: str | None) -> int:
    if not mana_cost:
        return 0
    front_cost = mana_cost.split("//", 1)[0]
    return len(_MANA_PIP_RE.findall(front_cost)) + len(_HYBRID_PIP_RE.findall(front_cost))


def _is_mana_dork(card: ResolvedDeckCard) -> bool:
    tags = {t.lower() for t in card.oracle_tags}
    if "mana-dork" in tags:
        return True
    text = card.oracle_text.lower()
    return "creature" in _front_type_words(card) and "{t}: add" in text


def _is_noncreature_token_generator(card: ResolvedDeckCard) -> bool:
    front_words = _front_type_words(card)
    if "creature" in front_words:
        return False
    tags = {t.lower() for t in card.oracle_tags}
    if tags & {
        "token-generator",
        "repeatable-token-generator",
        "creates-oracle-token",
        "creates-token-of-a-card",
    }:
        return True
    text = card.oracle_text.lower()
    if "create" in text and "token" in text and "creature" in text:
        return True
    if "land" in front_words and "becomes a" in text and "creature" in text:
        return True
    return False


def _is_topdeck_or_library_manipulator(card: ResolvedDeckCard) -> bool:
    tags = {t.lower() for t in card.oracle_tags}
    if tags & {"topdeck-manipulation", "library-manipulation", "brainstorm"}:
        return True
    text = card.oracle_text.lower()
    if (
        (
            "put " in text
            and ("on top of your library" in text or "on the bottom of your library" in text)
        )
        or ("look at the top" in text and "put" in text and "library" in text)
        or ("scry " in text and "draw" in text)
    ):
        return True
    return False


def _is_polymorph_spell(card: ResolvedDeckCard) -> bool:
    tags = {t.lower() for t in card.oracle_tags}
    if "polymorph" in tags:
        return True
    text = card.oracle_text.lower()
    return (
        "reveal cards from the top of your library until" in text and "onto the battlefield" in text
    )


def _matches_cheat_target(card: ResolvedDeckCard, target_types: Sequence[str]) -> bool:
    front_words = _front_type_words(card)
    subtypes = _all_subtypes(card)
    text = card.oracle_text.lower()
    keywords = {k.lower() for k in card.keywords}
    has_changeling = "changeling" in keywords or "is every creature type" in text

    for target in target_types:
        t = target.lower()
        if t == "creature" and "creature" in front_words:
            return True
        if t == "planeswalker" and "planeswalker" in front_words:
            return True
        if (
            t == "nonlegendary_creature"
            and "creature" in front_words
            and "legendary" not in front_words
        ):
            return True
        if t in front_words:
            return True
        if t in subtypes or (has_changeling and "creature" in front_words):
            return True
    return False


def _is_symmetrical_gy_hate(card: ResolvedDeckCard) -> bool:
    name_lower = (card.name or card.input_name).lower()
    if name_lower in _ONE_SIDED_GY_HATE_NAMES:
        return False
    if name_lower in (_SYMMETRICAL_GY_HATE_NAMES - _ONE_SIDED_GY_HATE_NAMES):
        return True

    text = card.oracle_text.lower()
    if "opponents control" in text or "opponent's graveyard" in text or "target opponent" in text:
        return False
    if (
        "exile all graveyards" in text
        or "cards in graveyards can't" in text
        or "creature cards in graveyards can't enter" in text
        or ("if a card would be put into a graveyard" in text and "exile it instead" in text)
    ):
        return True
    return False


def _is_self_mill(card: ResolvedDeckCard) -> bool:
    tags = {t.lower() for t in card.oracle_tags}
    if tags & {"self-mill", "mill-self", "dredge"}:
        return True
    text = card.oracle_text.lower()
    if "opponent mills" in text:
        return False
    if (
        "mill " in text
        or "dredge " in text
        or "surveil " in text
        or ("search your library for" in text and "into your graveyard" in text)
    ):
        return True
    return False


def _is_stax_piece(card: ResolvedDeckCard) -> bool:
    tags = {t.lower() for t in card.oracle_tags}
    if tags & {"stax", "tax", "tax-attack", "tax-block", "hatebear", "prison", "rule-of-law"}:
        return True
    text = card.oracle_text.lower()
    return (
        ("spells your opponents cast cost" in text and "more" in text)
        or "can't cast more than one" in text
        or ("permanents" in text and "don't untap" in text)
        or ("opponents can't" in text and ("cast" in text or "search" in text or "draw" in text))
    )


def _matches_discount_type(card: ResolvedDeckCard, discounted_types: Sequence[str]) -> bool:
    front_words = _front_type_words(card)
    card_colors = {c.upper() for c in card.colors}
    color_letter_map = {
        "white": "W",
        "blue": "U",
        "black": "B",
        "red": "R",
        "green": "G",
    }
    for dt in discounted_types:
        d = dt.lower()
        if d == "nonland" and not _is_land(card):
            return True
        if d == "historic" and bool(front_words & {"artifact", "legendary", "saga"}):
            return True
        if d in front_words:
            return True
        if d in color_letter_map and color_letter_map[d] in card_colors:
            return True
    return False


def evaluate_deck_with_lenses(
    commanders: Sequence[ResolvedDeckCard],
    mainboard: Sequence[ResolvedDeckCard],
    active_lenses: Sequence[ActiveLens] | None = None,
) -> DeckLensEvaluation:
    """Evaluate every card in the 99 under all active Commander Lenses."""
    lenses = (
        list(active_lenses) if active_lenses is not None else detect_commander_lenses(commanders)
    )
    lens_by_type: dict[LensType, ActiveLens] = {lens.lens_type: lens for lens in lenses}

    adjustments: dict[str, CardLensAdjustment] = {}
    enablers: list[str] = []
    payoffs: list[str] = []
    multipliers: list[str] = []
    anti_synergies: list[CardLensAdjustment] = []

    baseline_adjustments: dict[str, float] = {
        "draw_target_delta": 0.0,
        "ramp_target_delta": 0.0,
        "self_mill_virtual_draws": 0.0,
        "stax_wincon_weight": 1.0,
        "speed_penalty_relief": 0.0,
    }

    if "COMMAND_ZONE_VALUE_LENS" in lens_by_type:
        cz_cfg = lens_by_type["COMMAND_ZONE_VALUE_LENS"].config
        baseline_adjustments["draw_target_delta"] = float(cz_cfg.get("draw_target_delta", -2.0))
        baseline_adjustments["ramp_target_delta"] = float(cz_cfg.get("ramp_target_delta", 0.0))

    if "STAX_CONTROL_LENS" in lens_by_type:
        stax_cfg = lens_by_type["STAX_CONTROL_LENS"].config
        baseline_adjustments["stax_wincon_weight"] = float(
            stax_cfg.get("stax_weight_multiplier", 1.5)
        )
        baseline_adjustments["speed_penalty_relief"] = float(
            stax_cfg.get("speed_penalty_relief", 1.1)
        )

    raw_cmc_sum = 0.0
    effective_cmc_sum = 0.0
    nonland_count = 0

    for card in mainboard:
        card_name = card.name or card.input_name
        raw_cmc = float(card.cmc or 0.0)
        effective_cmc = raw_cmc
        synergy_delta = 0.0
        role: LensRoleClassification = "neutral"
        anti_reason: str | None = None
        applied: list[LensType] = []
        notes: list[str] = []

        front_words = _front_type_words(card)
        subtypes = _all_subtypes(card)
        tags = {t.lower() for t in card.oracle_tags}
        text = card.oracle_text.lower()
        is_land_card = _is_land(card)

        # 1. POLYMORPH_CHEAT_LENS
        if "POLYMORPH_CHEAT_LENS" in lens_by_type:
            poly_cfg = lens_by_type["POLYMORPH_CHEAT_LENS"].config
            target_types = list(poly_cfg.get("cheat_target_types") or ["creature"])
            cheat_ecmc = float(poly_cfg.get("cheat_ecmc", 4.5))
            min_payoff_cmc = float(poly_cfg.get("min_payoff_cmc", 6.0))
            small_max = float(poly_cfg.get("small_creature_cmc_max", 3.0))
            penalize_small = bool(poly_cfg.get("penalize_small_creatures", False))

            if _matches_cheat_target(card, target_types) and raw_cmc >= min_payoff_cmc:
                effective_cmc = min(effective_cmc, cheat_ecmc)
                synergy_delta += 1.6 + min(0.8, (raw_cmc - min_payoff_cmc) * 0.15)
                role = "payoff"
                applied.append("POLYMORPH_CHEAT_LENS")
                notes.append(
                    f"Cheat target ({raw_cmc:g} CMC -> {effective_cmc:g} eCMC) "
                    "via Polymorph/Cheat Lens."
                )

            elif penalize_small and "creature" in front_words and raw_cmc <= small_max:
                is_dork = _is_mana_dork(card)
                penalty = -2.0 if (is_dork or raw_cmc <= 2.0) else -1.4
                synergy_delta += penalty
                role = "anti_synergy"
                anti_reason = (
                    "1-2 mana dork / small creature dilutes high-impact polymorph hits."
                    if is_dork or raw_cmc <= 2.0
                    else "Small creature reduces reliability of polymorph triggers."
                )
                applied.append("POLYMORPH_CHEAT_LENS")
                notes.append(anti_reason)

            elif poly_cfg.get("rewards_nonhuman_enablers") and (
                "creature" in front_words and "human" not in subtypes and raw_cmc <= 3.0
            ):
                synergy_delta += 1.5
                role = "enabler"
                applied.append("POLYMORPH_CHEAT_LENS")
                notes.append("Cheap non-Human attacker enables Winota triggers.")

            if _is_polymorph_spell(card):
                synergy_delta += 1.8
                if role == "neutral":
                    role = "multiplier"
                if "POLYMORPH_CHEAT_LENS" not in applied:
                    applied.append("POLYMORPH_CHEAT_LENS")
                notes.append("Redundant polymorph effect multiplies cheat consistency.")

            if poly_cfg.get("rewards_noncreature_tokens") and _is_noncreature_token_generator(card):
                synergy_delta += 1.7
                if role == "neutral":
                    role = "enabler"
                if "POLYMORPH_CHEAT_LENS" not in applied:
                    applied.append("POLYMORPH_CHEAT_LENS")
                notes.append(
                    "Non-creature token generator provides polymorph fodder without diluting hits."
                )

            if poly_cfg.get("rewards_topdeck_manipulation") and _is_topdeck_or_library_manipulator(
                card
            ):
                if role != "anti_synergy":
                    synergy_delta += 1.6
                    if role == "neutral":
                        role = "enabler"
                    if "POLYMORPH_CHEAT_LENS" not in applied:
                        applied.append("POLYMORPH_CHEAT_LENS")
                    notes.append(
                        "Library/topdeck manipulation sets up cheat targets from hand or top."
                    )

        # 2. GRAVEYARD_ENGINE_LENS
        if "GRAVEYARD_ENGINE_LENS" in lens_by_type:
            gy_cfg = lens_by_type["GRAVEYARD_ENGINE_LENS"].config
            draw_factor = float(gy_cfg.get("self_mill_draw_factor", 0.45))
            reanimate_discount = float(gy_cfg.get("reanimate_ecmc_discount", 2.0))
            flag_gy_hate = bool(gy_cfg.get("flag_symmetrical_gy_hate", True))

            if flag_gy_hate and _is_symmetrical_gy_hate(card):
                synergy_delta -= 2.2
                role = "anti_synergy"
                anti_reason = "Symmetrical graveyard hate shuts down your own graveyard engine."
                if "GRAVEYARD_ENGINE_LENS" not in applied:
                    applied.append("GRAVEYARD_ENGINE_LENS")
                notes.append(anti_reason)
            elif _is_self_mill(card):
                if role != "anti_synergy":
                    synergy_delta += 1.4
                    if role == "neutral":
                        role = "enabler"
                    baseline_adjustments["self_mill_virtual_draws"] += draw_factor * card.quantity
                    if "GRAVEYARD_ENGINE_LENS" not in applied:
                        applied.append("GRAVEYARD_ENGINE_LENS")
                    notes.append(
                        f"Self-mill credited as +{draw_factor:.2f} virtual card advantage."
                    )
            elif tags & {"reanimate", "reanimate-creature"} or (
                "from your graveyard" in text and "onto the battlefield" in text
            ):
                if role != "anti_synergy":
                    synergy_delta += 1.5
                    if role == "neutral":
                        role = "enabler"
                    if "GRAVEYARD_ENGINE_LENS" not in applied:
                        applied.append("GRAVEYARD_ENGINE_LENS")
                    notes.append("Reanimation enabler lowers cost of top-end graveyard threats.")
            elif "creature" in front_words and raw_cmc >= 6.0 and role != "anti_synergy":
                discounted_gy = max(3.5, raw_cmc - reanimate_discount)
                if discounted_gy < effective_cmc:
                    effective_cmc = discounted_gy
                synergy_delta += 1.1
                if role == "neutral":
                    role = "payoff"
                if "GRAVEYARD_ENGINE_LENS" not in applied:
                    applied.append("GRAVEYARD_ENGINE_LENS")
                notes.append(f"Graveyard recursion reduces effective CMC to {effective_cmc:g}.")

        # 3. COST_REDUCTION_LENS
        if "COST_REDUCTION_LENS" in lens_by_type and not is_land_card:
            cr_cfg = lens_by_type["COST_REDUCTION_LENS"].config
            discounted_types = list(cr_cfg.get("discounted_types") or ["nonland"])
            avg_discount = float(cr_cfg.get("avg_discount", 2.0))
            min_ecmc = float(cr_cfg.get("min_ecmc", 1.0))

            if _matches_discount_type(card, discounted_types):
                pip_floor = float(_count_colored_pips(card.mana_cost))
                discounted = max(pip_floor, min_ecmc, raw_cmc - avg_discount)
                if discounted < effective_cmc:
                    effective_cmc = discounted
                    if role != "anti_synergy":
                        synergy_delta += 0.7
                        if role == "neutral" and raw_cmc >= 4.0:
                            role = "payoff"
                    if "COST_REDUCTION_LENS" not in applied:
                        applied.append("COST_REDUCTION_LENS")
                    notes.append(
                        f"Commander cost reduction lowers eCMC from {raw_cmc:g} "
                        f"to {effective_cmc:g}."
                    )

        # 4. COMMAND_ZONE_VALUE_LENS
        if "COMMAND_ZONE_VALUE_LENS" in lens_by_type and role != "anti_synergy":
            cz_cfg = lens_by_type["COMMAND_ZONE_VALUE_LENS"].config
            kw_lower = {k.lower() for k in card.keywords}
            is_evasive = (
                "creature" in front_words
                and raw_cmc <= 2.0
                and (
                    bool(
                        kw_lower
                        & {"flying", "menace", "shadow", "fear", "intimidate", "horsemanship"}
                    )
                    or "can't be blocked" in text
                )
            )
            if cz_cfg.get("rewards_evasive_creatures") and is_evasive:
                synergy_delta += 1.2
                if role == "neutral":
                    role = "enabler"
                if "COMMAND_ZONE_VALUE_LENS" not in applied:
                    applied.append("COMMAND_ZONE_VALUE_LENS")
                notes.append("Cheap evasive attacker converts combat into command-zone triggers.")
            if cz_cfg.get("rewards_topdeck_manipulation") and _is_topdeck_or_library_manipulator(
                card
            ):
                synergy_delta += 1.5
                if role == "neutral":
                    role = "enabler"
                if "COMMAND_ZONE_VALUE_LENS" not in applied:
                    applied.append("COMMAND_ZONE_VALUE_LENS")
                notes.append("Topdeck manipulation amplifies command-zone flip damage.")
            if cz_cfg.get("rewards_sacrifice_fodder") and (
                tags & {"sacrifice-outlet", "treasure", "token-generator"}
                or ("treasure" in text and "create" in text)
                or ("sacrifice" in text and "fetch" in text)
            ):
                synergy_delta += 1.3
                if role == "neutral":
                    role = "enabler"
                if "COMMAND_ZONE_VALUE_LENS" not in applied:
                    applied.append("COMMAND_ZONE_VALUE_LENS")
                notes.append("Sacrifice/Treasure generator fuels Korvold draw triggers.")
            if cz_cfg.get("rewards_nonland_mana") and (
                not is_land_card and bool(tags & {"ramp", "mana-rock", "mana-dork", "fast-mana"})
            ):
                synergy_delta += 1.2
                if role == "neutral":
                    role = "enabler"
                if "COMMAND_ZONE_VALUE_LENS" not in applied:
                    applied.append("COMMAND_ZONE_VALUE_LENS")
                notes.append("Nonland mana permanent is doubled by Kinnan.")

        # 5. STAX_CONTROL_LENS
        if "STAX_CONTROL_LENS" in lens_by_type and role != "anti_synergy" and _is_stax_piece(card):
            stax_mult = float(
                lens_by_type["STAX_CONTROL_LENS"].config.get("stax_weight_multiplier", 1.5)
            )
            synergy_delta += round(1.1 * stax_mult, 2)
            if role == "neutral":
                role = "payoff"
            if "STAX_CONTROL_LENS" not in applied:
                applied.append("STAX_CONTROL_LENS")
            notes.append("Tax/lock piece reinforced under Stax Control Lens.")

        if not is_land_card:
            raw_cmc_sum += raw_cmc * card.quantity
            effective_cmc_sum += effective_cmc * card.quantity
            nonland_count += card.quantity

        adj = CardLensAdjustment(
            card_name=card_name,
            oracle_id=card.oracle_id,
            raw_cmc=round(raw_cmc, 2),
            effective_cmc=round(effective_cmc, 2),
            role_classification=role,
            synergy_delta=round(synergy_delta, 2),
            anti_synergy_reason=anti_reason,
            applied_lenses=applied,
            notes=notes,
        )
        adjustments[card_name] = adj

        if role == "enabler":
            enablers.append(card_name)
        elif role == "payoff":
            payoffs.append(card_name)
        elif role == "multiplier":
            multipliers.append(card_name)
        elif role == "anti_synergy":
            anti_synergies.append(adj)

    raw_avg = round(raw_cmc_sum / nonland_count, 2) if nonland_count else 0.0
    eff_avg = round(effective_cmc_sum / nonland_count, 2) if nonland_count else 0.0

    return DeckLensEvaluation(
        active_lenses=lenses,
        card_adjustments=adjustments,
        raw_avg_cmc=raw_avg,
        effective_avg_cmc=eff_avg,
        enablers=enablers,
        payoffs=payoffs,
        anti_synergies=anti_synergies,
        baseline_adjustments=baseline_adjustments,
    )
