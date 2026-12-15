"""End-to-end Commander deck analysis aggregator: Power, Build Score, Brackets & Insights."""

from __future__ import annotations

from collections.abc import Sequence

from app.analyzer.brackets import BRACKET_NAMES, evaluate_official_bracket
from app.analyzer.mana_math import evaluate_color_fixing, is_land_card
from app.analyzer.models import (
    BracketMismatchAlert,
    CardScoreBreakdown,
    DeckAnalysisReport,
    ImprovementSuggestion,
    ManaCurveBucket,
    OfficialBracketReport,
    SimulationMetricsInput,
)
from app.analyzer.pillars import (
    classify_card_roles,
    score_card_quality,
    score_effective_speed,
    score_interaction_resilience,
    score_mana_base_consistency,
    score_synergy,
    score_wincons_combos,
)
from app.combos.spellbook import ComboLookupResponse
from app.importers.models import ResolvedDeckCard
from app.lenses import detect_commander_lenses, evaluate_deck_with_lenses


def _effective_bracket_from_power(power: float) -> int:
    if power < 3.0:
        return 1
    if power < 5.5:
        return 2
    if power < 7.3:
        return 3
    if power < 8.8:
        return 4
    return 5


def _build_mismatch_alert(
    official_bracket: OfficialBracketReport,
    effective_bracket: int,
    power_rating: float,
) -> BracketMismatchAlert:
    off_b = official_bracket.official_bracket
    eff_name = BRACKET_NAMES[effective_bracket]
    off_name = official_bracket.bracket_name

    if off_b > effective_bracket:
        triggers = "; ".join(r.message for r in official_bracket.reasons[:2])
        return BracketMismatchAlert(
            has_mismatch=True,
            direction="over_bracketed",
            headline=(
                f"Over-Bracketed: Official Bracket {off_b} ({off_name}), "
                f"plays like Bracket {effective_bracket} ({eff_name})"
            ),
            explanation=(
                f"Your deck's Power Rating ({power_rating:.1f}/10) plays around Bracket "
                f"{effective_bracket}, but specific cards/combos lock its Official Bracket Floor "
                f"at {off_b}. {triggers}"
            ).strip(),
        )

    if effective_bracket > off_b:
        return BracketMismatchAlert(
            has_mismatch=True,
            direction="under_bracketed",
            headline=(
                f"Under-Bracketed: Official Bracket {off_b} ({off_name}), "
                f"plays like Bracket {effective_bracket} ({eff_name})"
            ),
            explanation=(
                f"Despite meeting Official Bracket {off_b} card restrictions, high synergy, "
                f"velocity, and efficiency give this deck Bracket {effective_bracket} table power "
                f"({power_rating:.1f}/10)."
            ),
        )

    return BracketMismatchAlert(
        has_mismatch=False,
        direction="aligned",
        headline=f"Aligned: Bracket {off_b} ({off_name})",
        explanation=(
            f"Your Official Bracket Floor ({off_b}) matches your deck's Effective Play Bracket "
            f"({effective_bracket}) at Power Rating {power_rating:.1f}/10."
        ),
    )


def _build_mana_curve(
    mainboard: Sequence[ResolvedDeckCard],
    lens_eval_adjustments: dict[str, object],
) -> list[ManaCurveBucket]:
    labels = ["0", "1", "2", "3", "4", "5", "6", "7+"]
    raw_counts = {lbl: 0 for lbl in labels}
    eff_counts = {lbl: 0 for lbl in labels}

    def _bucket(val: float) -> str:
        rounded = int(round(max(0.0, val)))
        return "7+" if rounded >= 7 else str(rounded)

    for card in mainboard:
        if is_land_card(card):
            continue
        name = card.name or card.input_name
        adj = lens_eval_adjustments.get(name)
        eff_cmc = adj.effective_cmc if adj is not None else card.cmc  # type: ignore[attr-defined]
        raw_counts[_bucket(card.cmc)] += card.quantity
        eff_counts[_bucket(eff_cmc)] += card.quantity

    return [
        ManaCurveBucket(
            cmc_label=lbl,
            raw_count=raw_counts[lbl],
            effective_count=eff_counts[lbl],
        )
        for lbl in labels
    ]


def analyze_deck(
    commanders: Sequence[ResolvedDeckCard],
    mainboard: Sequence[ResolvedDeckCard],
    *,
    combos: ComboLookupResponse | None = None,
    simulation_metrics: SimulationMetricsInput | None = None,
    deck_name: str | None = None,
) -> DeckAnalysisReport:
    """Run complete Three-Layer Commander Deck Analysis (Lenses + Brackets + 6 Pillars)."""
    all_cards = [*commanders, *mainboard]

    active_lenses = detect_commander_lenses(commanders)
    lens_eval = evaluate_deck_with_lenses(commanders, mainboard, active_lenses=active_lenses)
    official_bracket = evaluate_official_bracket(all_cards, combos=combos)
    color_fixing, untapped_ratio, total_lands = evaluate_color_fixing(commanders, mainboard)

    role_map: dict[str, set[str]] = {}
    role_counts: dict[str, int] = {}
    for card in all_cards:
        name = card.name or card.input_name
        roles = classify_card_roles(card)
        role_map[name] = roles
        if card.section == "mainboard":
            for r in roles:
                role_counts[r] = role_counts.get(r, 0) + card.quantity

    p_quality, per_card_quality = score_card_quality(
        mainboard, role_map, lens_eval, official_bracket
    )
    p_synergy = score_synergy(mainboard, role_map, lens_eval)
    p_wincons = score_wincons_combos(mainboard, role_map, lens_eval, combos)
    p_speed = score_effective_speed(
        commanders, mainboard, role_map, lens_eval, combos, simulation_metrics=simulation_metrics
    )
    p_interaction = score_interaction_resilience(mainboard, role_map)
    p_mana = score_mana_base_consistency(
        mainboard, role_map, lens_eval, color_fixing, untapped_ratio, total_lands
    )

    pillars = [p_quality, p_synergy, p_wincons, p_speed, p_interaction, p_mana]

    # Power Rating (0.0 - 10.0)
    raw_power = (
        p_quality.score * 0.18
        + p_synergy.score * 0.14
        + p_wincons.score * 0.22
        + p_speed.score * 0.20
        + p_interaction.score * 0.14
        + p_mana.score * 0.12
    )
    # Compact 2-card combos + fast mana push ceiling toward 8.5 - 10.0
    if combos and combos.two_card_combos and official_bracket.permanent_fast_mana_count >= 2:
        raw_power += 0.9
    elif official_bracket.game_changer_count >= 5 and p_speed.score >= 7.0:
        raw_power += 0.6

    power_rating = round(max(0.0, min(10.0, raw_power)), 2)
    effective_bracket = _effective_bracket_from_power(power_rating)
    mismatch_alert = _build_mismatch_alert(official_bracket, effective_bracket, power_rating)

    # Deckbuilding Score (0% - 100%) focuses on commander utilization & structural soundness
    anti_qty = sum(
        c.quantity
        for c in mainboard
        if (adj := lens_eval.card_adjustments.get(c.name or c.input_name)) is not None
        and adj.role_classification == "anti_synergy"
    )
    raw_build = (
        p_synergy.score * 0.34
        + p_mana.score * 0.26
        + p_interaction.score * 0.20
        + p_quality.score * 0.10
        + p_wincons.score * 0.10
    ) * 10.0 - (anti_qty * 4.5)
    deckbuilding_score = round(max(0.0, min(100.0, raw_build)), 1)

    # Per-card breakdowns
    card_breakdowns: list[CardScoreBreakdown] = []
    for card in all_cards:
        name = card.name or card.input_name
        adj = lens_eval.card_adjustments.get(name)
        card_breakdowns.append(
            CardScoreBreakdown(
                name=name,
                section=card.section,
                quantity=card.quantity,
                raw_cmc=float(card.cmc or 0.0),
                effective_cmc=adj.effective_cmc if adj is not None else float(card.cmc or 0.0),
                roles=sorted(role_map.get(name, set())),
                lens_role=adj.role_classification if adj is not None else "neutral",
                synergy_delta=adj.synergy_delta if adj is not None else 0.0,
                quality_score=per_card_quality.get(name, 5.0),
                applied_lenses=adj.applied_lenses if adj is not None else [],
                anti_synergy_reason=adj.anti_synergy_reason if adj is not None else None,
                notes=adj.notes if adj is not None else [],
            )
        )

    anti_synergies = [b for b in card_breakdowns if b.lens_role == "anti_synergy"]
    top_synergy_cards = sorted(
        [b for b in card_breakdowns if b.synergy_delta > 0],
        key=lambda b: b.synergy_delta,
        reverse=True,
    )[:10]

    # Actionable Improvement Advisor
    improvements: list[ImprovementSuggestion] = []
    if anti_synergies:
        names = [c.name for c in anti_synergies]
        reasons = "; ".join(
            f"{c.name}: {c.anti_synergy_reason}"
            for c in anti_synergies[:3]
            if c.anti_synergy_reason
        )
        improvements.append(
            ImprovementSuggestion(
                category="anti_synergy",
                priority="high",
                title=f"Cut {len(anti_synergies)} Anti-Synergy Card(s)",
                description=(
                    f"These cards actively conflict with your active Commander Lens: {reasons}"
                ),
                target_cards=names,
            )
        )

    if mismatch_alert.direction == "over_bracketed" and official_bracket.downgrade_suggestions:
        trigger_cards = sorted({card for r in official_bracket.reasons for card in r.cards})
        improvements.append(
            ImprovementSuggestion(
                category="bracket_compliance",
                priority="high",
                title=f"Drop from Bracket {official_bracket.official_bracket} to Match Table Power",
                description=" ".join(official_bracket.downgrade_suggestions),
                target_cards=trigger_cards,
            )
        )

    shortages = [m for m in color_fixing if m.status == "shortage"]
    if shortages:
        shortage_desc = ", ".join(
            f"{m.color}: {m.sources}/{m.recommended_sources} sources "
            f"({m.prob_1_by_turn_3 * 100:.0f}% T3)"
            for m in shortages
        )
        improvements.append(
            ImprovementSuggestion(
                category="mana_base",
                priority="high",
                title="Fix Colored Mana Source Shortages",
                description=f"Hypergeometric fixing check flagged shortages in {shortage_desc}.",
                target_cards=[],
            )
        )

    if total_lands < 33 and p_speed.score < 8.0 and len(mainboard) >= 40:
        improvements.append(
            ImprovementSuggestion(
                category="mana_base",
                priority="medium",
                title="Add More Land Drops",
                description=(
                    f"Deck runs {total_lands} lands without full cEDH fast-mana density; "
                    "aim for 35–38 lands to avoid early mana screw."
                ),
                target_cards=[],
            )
        )

    if p_interaction.score < 5.5:
        improvements.append(
            ImprovementSuggestion(
                category="interaction",
                priority="medium",
                title="Increase Interaction & Commander Protection",
                description=(
                    "Interaction & Resilience scored below 5.5/10. Add instant-speed removal, "
                    "countermagic/stack answers, or a board wipe."
                ),
                target_cards=[],
            )
        )

    draw_delta = lens_eval.baseline_adjustments.get("draw_target_delta", 0.0)
    virtual_gy = lens_eval.baseline_adjustments.get("self_mill_virtual_draws", 0.0)
    eff_draw = role_counts.get("draw", 0) + virtual_gy
    draw_target = max(3.5, 9.0 + draw_delta)
    if eff_draw < draw_target * 0.65:
        improvements.append(
            ImprovementSuggestion(
                category="card_draw",
                priority="medium",
                title="Add Sustainable Card Advantage",
                description=(
                    f"Found ~{eff_draw:.1f} effective draw sources vs a target of "
                    f"{draw_target:.1f} for this commander."
                ),
                target_cards=[],
            )
        )

    return DeckAnalysisReport(
        deck_name=deck_name,
        power_rating=power_rating,
        deckbuilding_score=deckbuilding_score,
        official_bracket=official_bracket,
        effective_bracket=effective_bracket,
        effective_bracket_name=BRACKET_NAMES[effective_bracket],
        mismatch_alert=mismatch_alert,
        active_lenses=active_lenses,
        raw_avg_cmc=lens_eval.raw_avg_cmc,
        effective_avg_cmc=lens_eval.effective_avg_cmc,
        pillars=pillars,
        mana_curve=_build_mana_curve(mainboard, lens_eval.card_adjustments),
        color_fixing=color_fixing,
        untapped_land_ratio=untapped_ratio,
        total_lands=total_lands,
        role_counts=role_counts,
        anti_synergies=anti_synergies,
        top_synergy_cards=top_synergy_cards,
        card_breakdowns=card_breakdowns,
        improvements=improvements,
        used_simulation=(simulation_metrics is not None),
    )
