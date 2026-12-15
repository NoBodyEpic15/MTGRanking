"""Deterministic Official WotC Commander Bracket evaluator (December 2026 ruleset)."""

from __future__ import annotations

import json
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.analyzer.models import (
    BracketTrigger,
    GameChangerCategory,
    GameChangerMatch,
    OfficialBracketReport,
)
from app.card_intel.scryfall_parser import normalize_card_name
from app.combos.spellbook import ComboLookupResponse
from app.importers.models import ResolvedDeckCard

DEFAULT_BRACKETS_PATH = Path(__file__).resolve().parents[2] / "config" / "wotc_brackets.json"

BRACKET_NAMES: dict[int, str] = {
    1: "Exhibition",
    2: "Battlecruiser",
    3: "Clash",
    4: "High-Power",
    5: "Unlimited",
}


@lru_cache
def load_brackets_config(path: Path | None = None) -> dict[str, Any]:
    """Load official WotC brackets and Game Changers configuration."""
    target = path or DEFAULT_BRACKETS_PATH
    return json.loads(target.read_text(encoding="utf-8"))


def _card_name_candidates(card: ResolvedDeckCard) -> set[str]:
    candidates = {normalize_card_name(card.name or card.input_name)}
    if card.front_face_name:
        candidates.add(normalize_card_name(card.front_face_name))
    full_name = card.name or card.input_name
    if " // " in full_name:
        candidates.add(normalize_card_name(full_name.split(" // ", 1)[0]))
    return {c for c in candidates if c}


def _is_extra_turn_card(card: ResolvedDeckCard, extra_turn_set: set[str]) -> bool:
    if _card_name_candidates(card) & extra_turn_set:
        return True
    tags = {t.lower() for t in card.oracle_tags}
    if "extra-turn" in tags:
        return True
    text = card.oracle_text.lower()
    return "take an extra turn" in text or "takes an extra turn" in text


def _is_mld_card(card: ResolvedDeckCard, mld_set: set[str]) -> bool:
    if _card_name_candidates(card) & mld_set:
        return True
    tags = {t.lower() for t in card.oracle_tags}
    return "mass-land-denial" in tags


def evaluate_official_bracket(
    cards: Sequence[ResolvedDeckCard],
    combos: ComboLookupResponse | None = None,
    *,
    config_path: Path | None = None,
) -> OfficialBracketReport:
    """Compute the Official WotC Bracket Floor (1-5) and exact triggering cards/combos."""
    cfg = load_brackets_config(config_path)
    ruleset_version = str(cfg.get("ruleset_version") or "2026-12-14")
    exempt_set = {normalize_card_name(name) for name in (cfg.get("exempt_cards") or [])}

    gc_lookup: dict[str, GameChangerCategory] = {}
    raw_gc = cfg.get("game_changers") or {}
    for category, names in raw_gc.items():
        for name in names:
            norm = normalize_card_name(str(name))
            if norm and norm not in exempt_set:
                gc_lookup[norm] = category  # type: ignore[assignment]

    mld_set = {normalize_card_name(name) for name in (cfg.get("mass_land_denial_cards") or [])}
    extra_turn_set = {normalize_card_name(name) for name in (cfg.get("extra_turn_cards") or [])}

    game_changers: list[GameChangerMatch] = []
    seen_gc: set[str] = set()
    mld_cards: list[str] = []
    extra_turn_cards: list[str] = []

    for card in cards:
        display_name = card.name or card.input_name
        candidates = _card_name_candidates(card)

        if not (candidates & exempt_set):
            for cand in candidates:
                cat = gc_lookup.get(cand)
                if cat is not None and display_name not in seen_gc:
                    seen_gc.add(display_name)
                    game_changers.append(
                        GameChangerMatch(
                            name=display_name,
                            category=cat,
                            is_permanent_fast_mana=(cat == "permanent_fast_mana"),
                        )
                    )
                    break

        if _is_mld_card(card, mld_set) and display_name not in mld_cards:
            mld_cards.append(display_name)

        if _is_extra_turn_card(card, extra_turn_set) and display_name not in extra_turn_cards:
            extra_turn_cards.append(display_name)

    pfm_cards = [gc.name for gc in game_changers if gc.is_permanent_fast_mana]
    total_gc = len(game_changers)
    pfm_count = len(pfm_cards)

    two_card_combos = combos.two_card_combos if combos is not None else []
    two_card_combo_ids = [c.id for c in two_card_combos]

    # Multi-extra-turn intent: >= 2 extra-turn spells OR an extra-turn combo loop
    extra_turn_combo = False
    if combos is not None:
        all_exact = [
            *combos.two_card_combos,
            *combos.three_card_combos,
            *combos.four_plus_card_combos,
        ]
        for combo in all_exact:
            if any("extra turn" in p.lower() for p in combo.produces):
                extra_turn_combo = True
                break
    multi_extra_turn_intent = len(extra_turn_cards) >= 2 or extra_turn_combo

    reasons: list[BracketTrigger] = []
    bracket = 2

    if mld_cards:
        bracket = max(bracket, 5)
        reasons.append(
            BracketTrigger(
                rule="mass_land_denial",
                minimum_bracket=5,
                message=(
                    f"Contains Mass Land Denial ({', '.join(mld_cards)}), "
                    "which is restricted to Bracket 5 (Unlimited)."
                ),
                cards=mld_cards,
            )
        )

    if total_gc > 6:
        bracket = max(bracket, 5)
        reasons.append(
            BracketTrigger(
                rule="game_changers_over_6",
                minimum_bracket=5,
                message=(f"Runs {total_gc} Game Changers (Bracket 4 allows at most 6)."),
                cards=[gc.name for gc in game_changers],
            )
        )
    elif total_gc > 3:
        bracket = max(bracket, 4)
        reasons.append(
            BracketTrigger(
                rule="game_changers_over_3",
                minimum_bracket=4,
                message=(f"Runs {total_gc} Game Changers (Bracket 3 allows at most 3)."),
                cards=[gc.name for gc in game_changers],
            )
        )
    elif total_gc >= 1:
        bracket = max(bracket, 3)
        reasons.append(
            BracketTrigger(
                rule="game_changers_present",
                minimum_bracket=3,
                message=(
                    f"Runs {total_gc} Game Changer(s) "
                    f"({', '.join(gc.name for gc in game_changers)}); Brackets 1–2 allow 0."
                ),
                cards=[gc.name for gc in game_changers],
            )
        )

    if pfm_count > 3:
        bracket = max(bracket, 5)
        reasons.append(
            BracketTrigger(
                rule="permanent_fast_mana_over_3",
                minimum_bracket=5,
                message=(
                    f"Runs {pfm_count} Permanent Fast Mana Game Changers "
                    "(Bracket 4 allows at most 3)."
                ),
                cards=pfm_cards,
            )
        )
    elif pfm_count >= 1:
        bracket = max(bracket, 4)
        reasons.append(
            BracketTrigger(
                rule="permanent_fast_mana_present",
                minimum_bracket=4,
                message=(
                    f"Runs Permanent Fast Mana Game Changer(s) ({', '.join(pfm_cards)}); "
                    "Bracket 3 allows 0 Permanent Fast Mana Game Changers."
                ),
                cards=pfm_cards,
            )
        )

    if two_card_combos:
        bracket = max(bracket, 4)
        combo_cards = sorted({p.name for c in two_card_combos for p in c.pieces if p.is_in_deck})
        reasons.append(
            BracketTrigger(
                rule="two_card_combo",
                minimum_bracket=4,
                message=(
                    f"Contains {len(two_card_combos)} exact 2-card combo(s) "
                    "(disallowed below Bracket 4)."
                ),
                cards=combo_cards,
            )
        )

    if multi_extra_turn_intent:
        bracket = max(bracket, 4)
        reasons.append(
            BracketTrigger(
                rule="multi_extra_turn_intent",
                minimum_bracket=4,
                message=(
                    "Shows multi-extra-turn intent via multiple extra-turn spells or an "
                    "extra-turn combo loop (disallowed below Bracket 4)."
                ),
                cards=extra_turn_cards,
            )
        )

    downgrade_suggestions: list[str] = []
    if bracket == 5:
        if mld_cards:
            downgrade_suggestions.append(
                f"Cut Mass Land Denial ({', '.join(mld_cards)}) to drop out of Bracket 5."
            )
        if total_gc > 6:
            excess = total_gc - 6
            removable = [gc.name for gc in game_changers[:excess]]
            downgrade_suggestions.append(
                f"Cut {excess} Game Changer(s) (e.g., {', '.join(removable)}) "
                "to fit Bracket 4's limit of 6."
            )
        if pfm_count > 3:
            excess_pfm = pfm_count - 3
            downgrade_suggestions.append(
                f"Cut {excess_pfm} Permanent Fast Mana card(s) (from {', '.join(pfm_cards)}) "
                "to meet Bracket 4's limit of 3."
            )
    elif bracket == 4:
        if pfm_cards:
            downgrade_suggestions.append(
                f"Cut Permanent Fast Mana Game Changer(s) ({', '.join(pfm_cards)}) for Bracket 3."
            )
        if total_gc > 3:
            excess = total_gc - 3
            non_pfm = [gc.name for gc in game_changers if not gc.is_permanent_fast_mana]
            candidates = (
                non_pfm[:excess]
                if len(non_pfm) >= excess
                else [gc.name for gc in game_changers[:excess]]
            )
            downgrade_suggestions.append(
                f"Cut {excess} Game Changer(s) (e.g., {', '.join(candidates)}) "
                "to reach <= 3 for Bracket 3."
            )
        if two_card_combos:
            combo_summary = ", ".join(
                " + ".join(p.name for p in c.pieces) for c in two_card_combos[:2]
            )
            downgrade_suggestions.append(
                f"Break up 2-card combo(s) ({combo_summary}) to qualify for Bracket 3."
            )
        if multi_extra_turn_intent and len(extra_turn_cards) >= 2:
            downgrade_suggestions.append(
                f"Trim extra-turn spells ({', '.join(extra_turn_cards[1:])}) down to at most one."
            )
    elif bracket == 3:
        downgrade_suggestions.append(
            f"Cut Game Changer(s) ({', '.join(gc.name for gc in game_changers)}) "
            "to qualify for Bracket 2 (Battlecruiser)."
        )

    return OfficialBracketReport(
        ruleset_version=ruleset_version,
        official_bracket=bracket,
        bracket_name=BRACKET_NAMES[bracket],
        allowed_in_bracket_1=(bracket <= 2),
        game_changer_count=total_gc,
        permanent_fast_mana_count=pfm_count,
        game_changers=game_changers,
        two_card_combo_ids=two_card_combo_ids,
        mass_land_denial_cards=mld_cards,
        extra_turn_cards=extra_turn_cards,
        multi_extra_turn_intent=multi_extra_turn_intent,
        reasons=reasons,
        downgrade_suggestions=downgrade_suggestions,
    )
