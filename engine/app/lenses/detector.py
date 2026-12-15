"""Rule-based Commander DNA detector merged with curated commander_overrides.json."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.card_intel.scryfall_parser import normalize_card_name
from app.importers.models import ResolvedDeckCard
from app.lenses.models import ActiveLens, LensRuleModifier, LensType

DEFAULT_OVERRIDES_PATH = Path(__file__).resolve().parent / "commander_overrides.json"

_LENS_DISPLAY_NAMES: dict[LensType, str] = {
    "POLYMORPH_CHEAT_LENS": "Polymorph / Cheat Lens",
    "GRAVEYARD_ENGINE_LENS": "Graveyard Engine Lens",
    "COST_REDUCTION_LENS": "Cost Reduction Lens",
    "COMMAND_ZONE_VALUE_LENS": "Command Zone Value Lens",
    "STAX_CONTROL_LENS": "Stax & Resource Denial Lens",
}


@lru_cache
def load_commander_overrides(path: Path | None = None) -> dict[str, list[dict[str, Any]]]:
    """Load commander override definitions keyed by normalized commander name."""
    target = path or DEFAULT_OVERRIDES_PATH
    if not target.is_file():
        return {}
    payload = json.loads(target.read_text(encoding="utf-8"))
    raw_overrides = payload.get("overrides") or {}
    normalized: dict[str, list[dict[str, Any]]] = {}
    for name, entries in raw_overrides.items():
        if isinstance(entries, list):
            normalized[normalize_card_name(str(name))] = entries
    return normalized


def _build_rule_modifiers(lens_type: LensType, config: dict[str, Any]) -> list[LensRuleModifier]:
    if lens_type == "POLYMORPH_CHEAT_LENS":
        targets = ", ".join(str(t) for t in (config.get("cheat_target_types") or ["creature"]))
        cheat_ecmc = config.get("cheat_ecmc", 4.5)
        min_payoff = config.get("min_payoff_cmc", 6.0)
        modifiers = [
            LensRuleModifier(
                rule="effective_cmc_cheat_targets",
                description=(
                    f"High-CMC cheat targets ({targets}, CMC >= {min_payoff:g}) "
                    f"are evaluated at Effective CMC {cheat_ecmc:g} instead of full mana value."
                ),
                impact="Exempts cheated top-end threats from standard curve speed penalties.",
            )
        ]
        if config.get("rewards_noncreature_tokens", False):
            modifiers.append(
                LensRuleModifier(
                    rule="noncreature_token_enablers",
                    description=(
                        "Non-creature token generators are credited as polymorph fodder "
                        "without diluting library hits."
                    ),
                    impact="Boosts synergy score for token-making spells, lands, and artifacts.",
                )
            )
        if config.get("rewards_topdeck_manipulation", False):
            modifiers.append(
                LensRuleModifier(
                    rule="topdeck_library_manipulation",
                    description=(
                        "Brainstorm/Scroll Rack effects and library tuck spells "
                        "stack cheat targets."
                    ),
                    impact="Credits topdeck and hand-to-library manipulation as key enablers.",
                )
            )
        if config.get("penalize_small_creatures", False):
            max_cmc = config.get("small_creature_cmc_max", 3.0)
            modifiers.append(
                LensRuleModifier(
                    rule="small_creature_anti_synergy",
                    description=(
                        f"Low-impact creatures (CMC <= {max_cmc:g}, including mana dorks) "
                        "dilute polymorph flips."
                    ),
                    impact="Applies anti-synergy penalties to small creatures in the 99.",
                )
            )
        if config.get("rewards_nonhuman_enablers", False):
            modifiers.append(
                LensRuleModifier(
                    rule="nonhuman_attack_enablers",
                    description="Cheap non-Human creatures trigger Winota flips during combat.",
                    impact="Credits evasive/cheap non-Humans as enablers rather than whiffs.",
                )
            )
        return modifiers

    if lens_type == "GRAVEYARD_ENGINE_LENS":
        draw_factor = config.get("self_mill_draw_factor", 0.45)
        discount = config.get("reanimate_ecmc_discount", 2.0)
        return [
            LensRuleModifier(
                rule="self_mill_virtual_draw",
                description=(
                    f"Self-mill cards earn {int(draw_factor * 100)}% virtual card-advantage "
                    "credit because the graveyard acts as an accessible resource."
                ),
                impact="Raises Card Quality and Consistency scores for self-mill engines.",
            ),
            LensRuleModifier(
                rule="reanimate_effective_cmc",
                description=(
                    f"Expensive creatures (CMC >= 6) receive a -{discount:g} eCMC discount "
                    "when paired with graveyard recursion."
                ),
                impact="Prevents reanimation targets from inflating mana-curve penalties.",
            ),
            LensRuleModifier(
                rule="symmetrical_gy_hate_penalty",
                description=(
                    "Symmetrical graveyard hate (e.g., Rest in Peace, Grafdigger's Cage) "
                    "conflicts with your commander."
                ),
                impact="Flags self-harming graveyard hate as anti-synergy.",
            ),
        ]

    if lens_type == "COST_REDUCTION_LENS":
        types = ", ".join(str(t) for t in (config.get("discounted_types") or ["spell"]))
        discount = config.get("avg_discount", 2.0)
        return [
            LensRuleModifier(
                rule="cost_reduction_ecmc",
                description=(
                    f"Spells matching ({types}) receive up to -{discount:g} Effective CMC "
                    "discount down to their colored mana pip floor."
                ),
                impact="Adjusts effective curve and velocity for discounted spells.",
            )
        ]

    if lens_type == "COMMAND_ZONE_VALUE_LENS":
        draw_delta = config.get("draw_target_delta", -2.0)
        ramp_delta = config.get("ramp_target_delta", 0.0)
        return [
            LensRuleModifier(
                rule="command_zone_resource_baseline",
                description=(
                    f"Adjusts 99-card baselines (draw target {draw_delta:+g}, "
                    f"ramp target {ramp_delta:+g}) because your commander supplies value."
                ),
                impact=(
                    "Prevents penalizing synergy-focused lists for running fewer pure draw slots."
                ),
            )
        ]

    # STAX_CONTROL_LENS
    stax_mult = config.get("stax_weight_multiplier", 1.5)
    relief = config.get("speed_penalty_relief", 1.0)
    return [
        LensRuleModifier(
            rule="asymmetric_stax_control",
            description=(
                f"Tax, lock, and stax pieces are weighted {stax_mult:g}x alongside "
                f"+{relief:g} table-slowdown speed credit."
            ),
            impact="Evaluates prison/tax control by lock density rather than raw goldfish race.",
        )
    ]


def _detect_rule_based_for_commander(
    card: ResolvedDeckCard,
) -> list[tuple[LensType, str, dict[str, Any]]]:
    """Inspect a single commander's oracle_text, type_line, keywords, and oracle_tags."""
    text = card.oracle_text.lower()
    tags = {t.lower() for t in card.oracle_tags}
    keywords = {k.lower() for k in card.keywords}
    detected: list[tuple[LensType, str, dict[str, Any]]] = []

    # 1. POLYMORPH_CHEAT_LENS
    is_library_polymorph = (
        "reveal cards from the top of your library until" in text and "onto the battlefield" in text
    ) or "polymorph" in tags
    is_hand_or_top_cheat = ("from your hand onto the battlefield" in text and "put " in text) or (
        "look at the top" in text
        and "onto the battlefield" in text
        and ("creature" in text or "planeswalker" in text)
    )
    if is_library_polymorph:
        target_types: list[str] = []
        if "nonlegendary creature" in text:
            target_types.append("nonlegendary_creature")
        elif "creature" in text:
            target_types.append("creature")
        if "planeswalker" in text:
            target_types.append("planeswalker")
        if not target_types:
            target_types = ["creature"]
        detected.append(
            (
                "POLYMORPH_CHEAT_LENS",
                (
                    "Commander oracle text reveals from top of library to cheat threats "
                    "onto the battlefield."
                ),
                {
                    "cheat_target_types": target_types,
                    "cheat_ecmc": 4.5,
                    "min_payoff_cmc": 6.0,
                    "small_creature_cmc_max": 3.0,
                    "penalize_small_creatures": "creature" in text,
                    "rewards_noncreature_tokens": True,
                    "rewards_topdeck_manipulation": True,
                },
            )
        )
    elif is_hand_or_top_cheat:
        detected.append(
            (
                "POLYMORPH_CHEAT_LENS",
                "Commander cheats high-impact permanents onto the battlefield bypassing mana cost.",
                {
                    "cheat_target_types": ["creature"],
                    "cheat_ecmc": 4.2,
                    "min_payoff_cmc": 6.0,
                    "small_creature_cmc_max": 2.0,
                    "penalize_small_creatures": False,
                    "rewards_noncreature_tokens": False,
                    "rewards_topdeck_manipulation": "look at the top" in text,
                },
            )
        )

    # 2. GRAVEYARD_ENGINE_LENS
    is_gy_engine = (
        ("from your graveyard" in text and any(w in text for w in ("cast", "play", "return")))
        or ("mill" in text and "graveyard" in text)
        or ("leaves your graveyard" in text or "leave your graveyard" in text)
        or bool(tags & {"self-mill", "mill-self", "reanimate", "reanimate-creature"})
    )
    if is_gy_engine:
        detected.append(
            (
                "GRAVEYARD_ENGINE_LENS",
                (
                    "Commander uses self-mill or recursion to convert the graveyard "
                    "into an active engine."
                ),
                {
                    "self_mill_draw_factor": 0.45,
                    "reanimate_ecmc_discount": 2.0,
                    "flag_symmetrical_gy_hate": True,
                },
            )
        )

    # 3. COST_REDUCTION_LENS
    has_cost_reduction = (
        ("spells you cast cost" in text and "less to cast" in text)
        or bool(tags & {"cost-reducer", "cost-reduction"})
        or bool(keywords & {"affinity", "convoke", "delve", "improvise"})
    )
    if has_cost_reduction:
        discounted_types: list[str] = []
        for card_type in ("creature", "artifact", "enchantment", "instant", "sorcery", "historic"):
            if card_type in text:
                discounted_types.append(card_type)
        for color_word in ("white", "blue", "black", "red", "green"):
            if f"{color_word} spells you cast" in text:
                discounted_types.append(color_word)
        if not discounted_types:
            discounted_types = ["nonland"]
        detected.append(
            (
                "COST_REDUCTION_LENS",
                f"Commander reduces spell casting costs for: {', '.join(discounted_types)}.",
                {
                    "discounted_types": discounted_types,
                    "avg_discount": 2.0,
                    "min_ecmc": 1.0,
                },
            )
        )

    # 4. COMMAND_ZONE_VALUE_LENS
    has_cz_draw = (
        ("whenever" in text and "draw" in text)
        or ("you may draw" in text)
        or ("draw a card" in text and ("+" in text or "combat" in text or "ninjutsu" in text))
        or bool(tags & {"draw-engine"})
    )
    has_cz_ramp = (
        bool(re.search(r"whenever .* add \{", text))
        or ("tap an untapped" in text and "add {" in text)
        or bool(tags & {"ramp", "mana-dork"})
    )
    if has_cz_draw or has_cz_ramp:
        detected.append(
            (
                "COMMAND_ZONE_VALUE_LENS",
                "Commander reliably generates card draw or mana advantage from the command zone.",
                {
                    "draw_target_delta": -2.5 if has_cz_draw else 0.0,
                    "ramp_target_delta": -1.5 if has_cz_ramp else 0.0,
                },
            )
        )

    # 5. STAX_CONTROL_LENS
    has_stax = (
        ("spells your opponents cast cost" in text and "more to cast" in text)
        or ("opponents can't cast" in text or "players can't cast" in text)
        or ("don't untap" in text)
        or bool(tags & {"stax", "tax", "hatebear", "prison", "rule-of-law"})
    )
    if has_stax:
        detected.append(
            (
                "STAX_CONTROL_LENS",
                "Commander enforces asymmetric taxes, locks, or resource denial.",
                {
                    "stax_weight_multiplier": 1.5,
                    "speed_penalty_relief": 1.1,
                },
            )
        )

    return detected


def detect_commander_lenses(
    commanders: Sequence[ResolvedDeckCard],
    overrides: dict[str, list[dict[str, Any]]] | None = None,
) -> list[ActiveLens]:
    """Detect all active Commander Lenses for a deck's commander(s)."""
    override_map = overrides if overrides is not None else load_commander_overrides()
    aggregated: dict[LensType, dict[str, Any]] = {}

    for cmd in commanders:
        cmd_display = cmd.name or cmd.input_name
        candidate_keys = [normalize_card_name(cmd_display)]
        if cmd.front_face_name:
            candidate_keys.append(normalize_card_name(cmd.front_face_name))
        if cmd.input_name:
            candidate_keys.append(normalize_card_name(cmd.input_name))

        override_entries: list[dict[str, Any]] = []
        for key in candidate_keys:
            if key in override_map:
                override_entries = override_map[key]
                break

        rule_entries = _detect_rule_based_for_commander(cmd)
        rule_by_type: dict[LensType, tuple[str, dict[str, Any]]] = {
            lt: (reason, cfg) for lt, reason, cfg in rule_entries
        }
        override_by_type: dict[LensType, tuple[str, dict[str, Any]]] = {}
        for ov in override_entries:
            lt = ov["lens_type"]
            override_by_type[lt] = (
                str(ov.get("reason") or f"Matched curated override for {cmd_display}."),
                dict(ov.get("config") or {}),
            )

        seen_types: list[LensType] = list(override_by_type.keys())
        for lt in rule_by_type:
            if lt not in seen_types:
                seen_types.append(lt)

        for lt in seen_types:
            in_ov = lt in override_by_type
            in_rule = lt in rule_by_type
            if in_ov and in_rule:
                source: str = "both"
                confidence = 1.0
                reason = override_by_type[lt][0]
                cfg = {**rule_by_type[lt][1], **override_by_type[lt][1]}
            elif in_ov:
                source = "override"
                confidence = 1.0
                reason = override_by_type[lt][0]
                cfg = dict(override_by_type[lt][1])
            else:
                source = "rule_detector"
                confidence = 0.85
                reason = rule_by_type[lt][0]
                cfg = dict(rule_by_type[lt][1])

            bucket = aggregated.setdefault(
                lt,
                {
                    "sources": set(),
                    "confidence": 0.0,
                    "commanders": [],
                    "reasons": [],
                    "config": {},
                },
            )
            bucket["sources"].add(source)
            bucket["confidence"] = max(bucket["confidence"], confidence)
            if cmd_display not in bucket["commanders"]:
                bucket["commanders"].append(cmd_display)
            if reason not in bucket["reasons"]:
                bucket["reasons"].append(reason)
            # Merge configs across partner commanders cleanly.
            for k, v in cfg.items():
                if isinstance(v, list) and isinstance(bucket["config"].get(k), list):
                    merged = list(dict.fromkeys([*bucket["config"][k], *v]))
                    bucket["config"][k] = merged
                elif (
                    isinstance(v, (int, float)) and not isinstance(v, bool) and k.endswith("_delta")
                ):
                    bucket["config"][k] = float(bucket["config"].get(k, 0.0)) + float(v)
                else:
                    bucket["config"].setdefault(k, v)

    active: list[ActiveLens] = []
    for lens_type, info in aggregated.items():
        sources = info["sources"]
        if "both" in sources or ({"override", "rule_detector"}.issubset(sources)):
            merged_source = "both"
        elif "override" in sources:
            merged_source = "override"
        else:
            merged_source = "rule_detector"

        active.append(
            ActiveLens(
                lens_type=lens_type,
                display_name=_LENS_DISPLAY_NAMES[lens_type],
                source=merged_source,  # type: ignore[arg-type]
                confidence=info["confidence"],
                commanders_matched=info["commanders"],
                activation_reasons=info["reasons"],
                rule_modifiers=_build_rule_modifiers(lens_type, info["config"]),
                config=info["config"],
            )
        )

    return active
