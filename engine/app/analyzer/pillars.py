"""Six-pillar Commander evaluation scorers with transparent formulas and contributors."""

from __future__ import annotations

from collections.abc import Sequence

from app.analyzer.mana_math import is_land_card
from app.analyzer.models import (
    ColorFixingMetric,
    OfficialBracketReport,
    PillarContributor,
    PillarScore,
    SimulationMetricsInput,
)
from app.card_intel.oracle_tags import KNOWN_FAST_MANA_NAMES
from app.combos.spellbook import ComboLookupResponse
from app.importers.models import ResolvedDeckCard
from app.lenses.models import DeckLensEvaluation


def _clamp10(value: float) -> float:
    return round(max(0.0, min(10.0, value)), 2)


def classify_card_roles(card: ResolvedDeckCard) -> set[str]:
    """Classify functional MTG roles from Scryfall oracle_tags and deterministic text rules."""
    roles: set[str] = set()
    tags = {t.lower() for t in card.oracle_tags}
    text = card.oracle_text.lower()
    name = card.name or card.input_name
    land = is_land_card(card)

    if land:
        roles.add("land")

    if (
        "fast-mana" in tags
        or name in KNOWN_FAST_MANA_NAMES
        or (not land and card.cmc == 0.0 and bool(tags & {"ramp", "mana-rock", "ritual"}))
        or (not land and card.cmc <= 1.0 and "ritual" in tags)
    ):
        roles.add("fast_mana")
        roles.add("ramp")

    if (
        tags & {"ramp", "mana-rock", "mana-dork", "mana-dork-egg", "ritual"}
        or (not land and "{t}: add" in text)
        or ("search your library for" in text and "land" in text and "into your hand" not in text)
        or ("create" in text and "treasure" in text)
    ):
        roles.add("ramp")

    if (
        tags & {"draw", "draw-engine", "card-advantage", "draw-to-seven"}
        or "draw a card" in text
        or "draw two cards" in text
        or "draw three cards" in text
        or "draw cards equal" in text
        or "draws a card" in text
    ):
        roles.add("draw")

    if (
        tags & {"self-mill", "mill-self", "dredge"}
        or ("mill " in text and "opponent mills" not in text)
        or "surveil " in text
    ):
        roles.add("self_mill")

    is_tutor_text = "search your library for" in text and "basic land" not in text
    if any(t == "tutor" or t.startswith("tutor-") for t in tags) or is_tutor_text:
        roles.add("tutor")

    if any(t.startswith("counterspell") for t in tags) or (
        "counter target" in text and ("spell" in text or "ability" in text)
    ):
        roles.add("counterspell")
        roles.add("interaction")

    if (
        tags & {"free-spell", "counterspell-free", "cycle-c20-free-spell"}
        or "without paying its mana cost" in text
        or "without paying this spell's mana cost" in text
        or ("if you control a commander" in text and "without paying" in text)
        or ("exile a blue card from your hand" in text and "rather than pay" in text)
    ):
        roles.add("free_spell")

    if (
        any(t.startswith("sweeper") for t in tags)
        or "destroy all " in text
        or "exile all " in text
        or "return all nonland permanents" in text
        or "each creature gets -" in text
    ):
        roles.add("sweeper")
        roles.add("interaction")

    if any(t.startswith("removal") or t == "multi-removal" for t in tags) or (
        ("destroy target" in text or "exile target" in text or "return target" in text)
        and "graveyard" not in text
    ):
        roles.add("removal")
        roles.add("interaction")

    if (
        tags & {"protection", "gives-protection", "gains-protection"}
        or "gains hexproof" in text
        or "gain hexproof" in text
        or "gains indestructible" in text
        or "gain indestructible" in text
        or "phase out" in text
        or "phases out" in text
    ):
        roles.add("protection")

    if (
        tags & {"stax", "tax", "tax-attack", "tax-block", "hatebear", "prison", "rule-of-law"}
        or ("spells your opponents cast cost" in text and "more" in text)
        or "can't cast more than one" in text
        or ("permanents" in text and "don't untap" in text)
    ):
        roles.add("stax")

    if tags & {
        "token-generator",
        "repeatable-token-generator",
        "creates-oracle-token",
        "creates-token-of-a-card",
    } or ("create" in text and "token" in text):
        roles.add("token_generator")

    if tags & {"topdeck-manipulation", "library-manipulation", "brainstorm"} or (
        "put " in text
        and ("on top of your library" in text or "on the bottom of your library" in text)
    ):
        roles.add("topdeck_manipulation")

    if tags & {"reanimate", "reanimate-creature"} or (
        "from your graveyard" in text and "onto the battlefield" in text
    ):
        roles.add("reanimate")

    if (
        tags & {"sacrifice-outlet", "free-sacrifice-outlet"}
        or "sacrifice another creature:" in text
    ):
        roles.add("sacrifice_outlet")

    if "extra-turn" in tags or "extra turn" in text:
        roles.add("extra_turn")

    if "mass-land-denial" in tags:
        roles.add("mld")

    if (
        "you win the game" in text
        or "each opponent loses" in text
        or "additional combat phase" in text
        or "creatures you control get +" in text
        or (
            not land
            and card.cmc >= 7.0
            and ("creature" in card.type_line.lower() or "planeswalker" in card.type_line.lower())
        )
    ):
        roles.add("wincon_finisher")

    return roles


def compute_card_quality_value(
    card: ResolvedDeckCard,
    roles: set[str],
    effective_cmc: float,
    gc_names: set[str],
) -> float:
    """Compute individual efficiency score (0-10) without using raw dollar price."""
    name = card.name or card.input_name
    base = 4.2

    if "fast_mana" in roles:
        base += 3.6
    if name in gc_names:
        base += 2.2
    if "free_spell" in roles:
        base += 2.4
    if "tutor" in roles and effective_cmc <= 3.0:
        base += 2.2
    elif "tutor" in roles:
        base += 1.2
    if "counterspell" in roles and effective_cmc <= 2.0:
        base += 1.5
    if "ramp" in roles and effective_cmc <= 2.0:
        base += 1.2
    if "draw" in roles and effective_cmc <= 3.0:
        base += 1.3
    if "removal" in roles and effective_cmc <= 2.0:
        base += 1.1

    # EDHREC popularity weighting (ranking only, never price).
    if card.edhrec_rank is not None:
        if card.edhrec_rank <= 150:
            base += 1.4
        elif card.edhrec_rank <= 750:
            base += 0.9
        elif card.edhrec_rank <= 2500:
            base += 0.4

    # Penalty for clunky nonland spells that are NOT discounted/cheated by a Lens.
    if not is_land_card(card) and effective_cmc >= 6.0 and "wincon_finisher" not in roles:
        base -= min(1.5, (effective_cmc - 5.0) * 0.4)

    return _clamp10(base)


def score_card_quality(
    mainboard: Sequence[ResolvedDeckCard],
    role_map: dict[str, set[str]],
    lens_eval: DeckLensEvaluation,
    bracket_report: OfficialBracketReport,
) -> tuple[PillarScore, dict[str, float]]:
    """Pillar 1: Individual card efficiency, staple weighting, and EDHREC rank."""
    gc_names = {gc.name for gc in bracket_report.game_changers}
    nonlands = [c for c in mainboard if not is_land_card(c)]
    per_card_scores: dict[str, float] = {}
    contributors: list[PillarContributor] = []

    weighted_sum = 0.0
    total_qty = 0
    for card in mainboard:
        name = card.name or card.input_name
        roles = role_map.get(name, set())
        adj = lens_eval.card_adjustments.get(name)
        eff_cmc = adj.effective_cmc if adj is not None else float(card.cmc or 0.0)
        q_score = compute_card_quality_value(card, roles, eff_cmc, gc_names)
        per_card_scores[name] = q_score

        if not is_land_card(card):
            weighted_sum += q_score * card.quantity
            total_qty += card.quantity
            if q_score >= 6.8:
                contributors.append(
                    PillarContributor(
                        name=name,
                        impact=round(q_score, 2),
                        reason=(
                            f"High efficiency ({eff_cmc:g} eCMC)"
                            + (" • Game Changer" if name in gc_names else "")
                        ),
                    )
                )

    avg_nonland_quality = (weighted_sum / total_qty) if total_qty else 4.0
    # Stretch average card quality from [4.0, 9.0] onto [1.5, 10.0]
    score = _clamp10((avg_nonland_quality - 3.6) * 1.9 + 1.2)
    if not nonlands:
        score = 0.0

    contributors.sort(key=lambda c: c.impact, reverse=True)
    return (
        PillarScore(
            key="card_quality",
            label="Card Quality",
            score=score,
            weight=0.18,
            summary=(
                f"Average nonland card efficiency {avg_nonland_quality:.2f}/10 across "
                f"{total_qty} spells using effective CMC and role efficiency (price-agnostic)."
            ),
            formula="clamp((avg_nonland_quality - 3.6) * 1.9 + 1.2, 0, 10)",
            contributors=contributors[:10],
        ),
        per_card_scores,
    )


def score_synergy(
    mainboard: Sequence[ResolvedDeckCard],
    role_map: dict[str, set[str]],
    lens_eval: DeckLensEvaluation,
) -> PillarScore:
    """Pillar 2: Commander Lens enabler/payoff/multiplier density minus anti-synergies."""
    has_lenses = len(lens_eval.active_lenses) > 0
    contributors: list[PillarContributor] = []

    if has_lenses:
        pos_points = 0.0
        anti_penalty = 0.0
        for card in mainboard:
            name = card.name or card.input_name
            adj = lens_eval.card_adjustments.get(name)
            if adj is None:
                continue
            if adj.synergy_delta > 0:
                delta_total = adj.synergy_delta * card.quantity
                pos_points += delta_total
                contributors.append(
                    PillarContributor(
                        name=name,
                        impact=round(delta_total, 2),
                        reason=(
                            f"{adj.role_classification}: "
                            f"{adj.notes[0] if adj.notes else 'Lens match'}"
                        ),
                    )
                )
            elif adj.synergy_delta < 0:
                pen_total = abs(adj.synergy_delta) * card.quantity
                anti_penalty += pen_total
                contributors.append(
                    PillarContributor(
                        name=name,
                        impact=round(-pen_total, 2),
                        reason=adj.anti_synergy_reason or "Anti-synergy with commander plan.",
                    )
                )

        # ~32 positive lens points (~20 strong enablers/payoffs) reaches ~9.5/10 before penalties
        raw_synergy = 2.0 + min(8.0, (pos_points / 32.0) * 8.0)
        penalty_deduction = anti_penalty * 0.55
        score = _clamp10(raw_synergy - penalty_deduction)
        summary = (
            f"{len(lens_eval.enablers)} enablers, {len(lens_eval.payoffs)} payoffs, "
            f"{len(lens_eval.multipliers)} multipliers, and "
            f"{len(lens_eval.anti_synergies)} anti-synergy flag(s)."
        )
        formula = "clamp(2.0 + min(8.0, pos_points/32 * 8.0) - anti_penalty * 0.55, 0, 10)"
    else:
        # Generic cohesion fallback when no specialized lens activates
        cohesive_count = sum(
            c.quantity
            for c in mainboard
            if len(role_map.get(c.name or c.input_name, set()) - {"land"}) >= 1
        )
        score = _clamp10(2.5 + min(6.5, cohesive_count / 36.0 * 6.5))
        summary = (
            f"No specialized Commander Lens active; scored {cohesive_count} functional role cards."
        )
        formula = "clamp(2.5 + min(6.5, role_cards/36 * 6.5), 0, 10)"

    contributors.sort(key=lambda c: abs(c.impact), reverse=True)
    return PillarScore(
        key="synergy",
        label="Synergy & Anti-Synergy",
        score=score,
        weight=0.22,
        summary=summary,
        formula=formula,
        contributors=contributors[:10],
    )


def score_wincons_combos(
    mainboard: Sequence[ResolvedDeckCard],
    role_map: dict[str, set[str]],
    lens_eval: DeckLensEvaluation,
    combos: ComboLookupResponse | None,
) -> PillarScore:
    """Pillar 3: Spellbook combos, tutor assembly density, and non-combo win conditions."""
    contributors: list[PillarContributor] = []

    two_card = combos.two_card_combos if combos is not None else []
    three_card = combos.three_card_combos if combos is not None else []
    four_plus = combos.four_plus_card_combos if combos is not None else []
    near = combos.near_combos if combos is not None else []

    combo_pts = 0.0
    if two_card:
        combo_pts += 3.0 + min(2.0, (len(two_card) - 1) * 0.9)
        if any(c.uses_commander for c in two_card):
            combo_pts += 0.8
        contributors.append(
            PillarContributor(
                name=f"{len(two_card)}x 2-Card Combo(s)",
                impact=round(combo_pts, 2),
                reason="Exact 2-card combos provide compact lethal win lines.",
            )
        )
    if three_card:
        pts_3 = 1.6 + min(1.4, (len(three_card) - 1) * 0.6)
        if any(c.uses_commander for c in three_card) and not any(
            c.uses_commander for c in two_card
        ):
            pts_3 += 0.5
        combo_pts += pts_3
        contributors.append(
            PillarContributor(
                name=f"{len(three_card)}x 3-Card Combo(s)",
                impact=round(pts_3, 2),
                reason="3-card combo lines add redundant victory routes.",
            )
        )
    if four_plus:
        pts_4 = min(1.2, len(four_plus) * 0.5)
        combo_pts += pts_4
    if near:
        pts_near = min(0.8, len(near) * 0.25)
        combo_pts += pts_near

    tutor_count = sum(
        c.quantity for c in mainboard if "tutor" in role_map.get(c.name or c.input_name, set())
    )
    tutor_bonus = 0.0
    if two_card or three_card:
        tutor_bonus = min(2.2, tutor_count * 0.45)
    elif tutor_count:
        tutor_bonus = min(1.2, tutor_count * 0.25)
    if tutor_bonus > 0:
        contributors.append(
            PillarContributor(
                name=f"{tutor_count}x Tutor(s)",
                impact=round(tutor_bonus, 2),
                reason="Tutors dramatically increase wincon/combo assembly consistency.",
            )
        )

    noncombo_finishers = [
        c
        for c in mainboard
        if "wincon_finisher" in role_map.get(c.name or c.input_name, set())
        or (
            (adj := lens_eval.card_adjustments.get(c.name or c.input_name)) is not None
            and adj.role_classification == "payoff"
            and c.cmc >= 6.0
        )
    ]
    finisher_count = sum(c.quantity for c in noncombo_finishers)
    finisher_pts = min(4.8, finisher_count * 0.65)
    if finisher_pts > 0:
        contributors.append(
            PillarContributor(
                name=f"{finisher_count}x Non-Combo Finisher(s) / Cheated Threats",
                impact=round(finisher_pts, 2),
                reason="High-impact combat/drain finishers or cheated threats close out games.",
            )
        )

    stax_weight = lens_eval.baseline_adjustments.get("stax_wincon_weight", 1.0)
    stax_count = sum(
        c.quantity for c in mainboard if "stax" in role_map.get(c.name or c.input_name, set())
    )
    stax_lock_pts = 0.0
    if stax_weight > 1.0 and stax_count:
        stax_lock_pts = min(2.2, stax_count * 0.3 * stax_weight)
        contributors.append(
            PillarContributor(
                name=f"{stax_count}x Stax Lock Piece(s)",
                impact=round(stax_lock_pts, 2),
                reason="Weighted under Stax Control Lens as resource-lock victory axis.",
            )
        )

    raw_total = 1.4 + combo_pts + tutor_bonus + finisher_pts + stax_lock_pts
    score = _clamp10(raw_total)
    return PillarScore(
        key="wincons_combos",
        label="Wincons & Combos",
        score=score,
        weight=0.18,
        summary=(
            f"{len(two_card)} two-card, {len(three_card)} three-card combos; "
            f"{tutor_count} tutor(s); {finisher_count} finisher/payoff threats."
        ),
        formula="clamp(1.4 + combo_pts + tutor_bonus + finisher_pts + stax_lock_pts, 0, 10)",
        contributors=contributors[:10],
    )


def score_effective_speed(
    commanders: Sequence[ResolvedDeckCard],
    mainboard: Sequence[ResolvedDeckCard],
    role_map: dict[str, set[str]],
    lens_eval: DeckLensEvaluation,
    combos: ComboLookupResponse | None,
    simulation_metrics: SimulationMetricsInput | None = None,
) -> PillarScore:
    """Pillar 4: Effective speed from Track B SimulationReport or static eCMC velocity."""
    contributors: list[PillarContributor] = []
    relief = lens_eval.baseline_adjustments.get("speed_penalty_relief", 0.0)

    if simulation_metrics is not None:
        mana_score = min(
            4.5,
            max(0.0, (simulation_metrics.avg_mana_t3 - 2.4) * 1.1)
            + max(0.0, (simulation_metrics.avg_mana_t4 - 3.4) * 0.6),
        )
        payoff_turn = (
            simulation_metrics.avg_lens_payoff_turn
            or simulation_metrics.avg_commander_cast_turn
            or 4.5
        )
        turn_score = max(0.0, min(4.2, (7.5 - payoff_turn) * 1.0))
        combo_speed = 0.0
        if simulation_metrics.avg_combo_assembly_turn is not None:
            combo_speed = max(
                0.0, min(2.0, (8.5 - simulation_metrics.avg_combo_assembly_turn) * 0.45)
            )

        score = _clamp10(1.5 + mana_score + turn_score + combo_speed + relief * 0.7)
        contributors.append(
            PillarContributor(
                name="Goldfish Simulation",
                impact=score,
                reason=(
                    f"Avg T3 mana={simulation_metrics.avg_mana_t3:.2f}, "
                    f"payoff/commander turn={payoff_turn:.2f} "
                    f"({simulation_metrics.iterations} runs)."
                ),
            )
        )
        return PillarScore(
            key="effective_speed",
            label="Effective Speed & Velocity",
            score=score,
            weight=0.16,
            summary=(
                f"Simulation-backed velocity: T3 avg mana {simulation_metrics.avg_mana_t3:.2f}, "
                f"key payoff turn {payoff_turn:.2f}."
            ),
            formula="simulation_mana_velocity + payoff_turn_score + combo_speed + lens_relief",
            used_simulation=True,
            contributors=contributors,
        )

    # Static velocity grounded in effective_avg_cmc (not raw CMC!)
    eff_avg_cmc = lens_eval.effective_avg_cmc
    fast_mana_count = sum(
        c.quantity for c in mainboard if "fast_mana" in role_map.get(c.name or c.input_name, set())
    )
    ramp_count = sum(
        c.quantity for c in mainboard if "ramp" in role_map.get(c.name or c.input_name, set())
    )
    tutor_count = sum(
        c.quantity for c in mainboard if "tutor" in role_map.get(c.name or c.input_name, set())
    )
    two_card_count = len(combos.two_card_combos) if combos is not None else 0

    # Curve speed: eCMC <= 2.0 => ~4.6, eCMC ~3.0 => ~3.1, eCMC ~4.2 => ~1.3
    curve_pts = max(0.4, min(4.8, (4.8 - eff_avg_cmc) * 1.45))
    ramp_pts = min(2.4, ramp_count * 0.2) + min(2.6, fast_mana_count * 0.65)
    lethality_pts = min(1.8, two_card_count * 0.75 + tutor_count * 0.18)

    # Slight adjustment for low-CMC commanders vs expensive commanders without ramp
    avg_cmd_cmc = sum(c.cmc for c in commanders) / len(commanders) if commanders else 4.0
    cmd_pts = max(-0.5, min(0.8, (4.0 - avg_cmd_cmc) * 0.25))

    score = _clamp10(1.2 + curve_pts + ramp_pts + lethality_pts + cmd_pts + relief * 0.65)
    contributors.extend(
        [
            PillarContributor(
                name="Effective Curve (eCMC)",
                impact=round(curve_pts, 2),
                reason=(
                    f"Effective avg CMC is {eff_avg_cmc:.2f} (vs raw {lens_eval.raw_avg_cmc:.2f})."
                ),
            ),
            PillarContributor(
                name=f"Ramp ({ramp_count}) & Fast Mana ({fast_mana_count})",
                impact=round(ramp_pts, 2),
                reason="Mana acceleration compresses key threat and commander turns.",
            ),
        ]
    )
    if relief > 0:
        contributors.append(
            PillarContributor(
                name="Stax Speed Relief",
                impact=round(relief * 0.65, 2),
                reason="Tax/stax slowdown offsets slower win clock.",
            )
        )

    return PillarScore(
        key="effective_speed",
        label="Effective Speed & Velocity",
        score=score,
        weight=0.16,
        summary=(
            f"Static velocity from {eff_avg_cmc:.2f} eCMC (raw {lens_eval.raw_avg_cmc:.2f}), "
            f"{ramp_count} ramp ({fast_mana_count} fast mana)."
        ),
        formula=(
            "clamp(1.2 + curve(eCMC) + ramp + fast_mana + lethality + "
            "cmd_cmc + stax_relief, 0, 10)"
        ),
        used_simulation=False,
        contributors=contributors,
    )


def score_interaction_resilience(
    mainboard: Sequence[ResolvedDeckCard],
    role_map: dict[str, set[str]],
) -> PillarScore:
    """Pillar 5: Stack interaction, instant/targeted removal, free spells, sweepers, protection."""
    removal_count = 0
    counter_count = 0
    free_count = 0
    sweeper_count = 0
    protection_count = 0
    stax_count = 0
    contributors: list[PillarContributor] = []

    for card in mainboard:
        name = card.name or card.input_name
        roles = role_map.get(name, set())
        qty = card.quantity
        if "removal" in roles:
            removal_count += qty
        if "counterspell" in roles:
            counter_count += qty
        if "free_spell" in roles:
            free_count += qty
        if "sweeper" in roles:
            sweeper_count += qty
        if "protection" in roles:
            protection_count += qty
        if "stax" in roles:
            stax_count += qty

        if roles & {"free_spell", "counterspell", "sweeper", "protection"}:
            eff = 1.4 if "free_spell" in roles else 0.9
            contributors.append(
                PillarContributor(
                    name=name,
                    impact=eff,
                    reason=", ".join(
                        sorted(
                            roles
                            & {"free_spell", "counterspell", "sweeper", "protection", "removal"}
                        )
                    ),
                )
            )

    total_interaction = removal_count + counter_count + sweeper_count
    # 12 interaction pieces + 2 sweepers + 2 protection + free spells reaches ~9.5
    interaction_pts = min(5.5, (total_interaction / 12.0) * 5.0)
    sweeper_pts = min(1.3, sweeper_count * 0.45)
    protection_pts = min(1.5, protection_count * 0.5)
    free_pts = min(1.8, free_count * 0.7)
    stax_pts = min(0.8, stax_count * 0.25)

    score = _clamp10(0.8 + interaction_pts + sweeper_pts + protection_pts + free_pts + stax_pts)
    contributors.sort(key=lambda c: c.impact, reverse=True)
    return PillarScore(
        key="interaction_resilience",
        label="Interaction & Resilience",
        score=score,
        weight=0.14,
        summary=(
            f"{removal_count} removal, {counter_count} counterspells ({free_count} free), "
            f"{sweeper_count} sweepers, {protection_count} protection."
        ),
        formula=(
            "clamp(0.8 + interaction_pts + sweeper_pts + protection_pts + "
            "free_pts + stax_pts, 0, 10)"
        ),
        contributors=contributors[:10],
    )


def score_mana_base_consistency(
    mainboard: Sequence[ResolvedDeckCard],
    role_map: dict[str, set[str]],
    lens_eval: DeckLensEvaluation,
    color_fixing: Sequence[ColorFixingMetric],
    untapped_ratio: float,
    total_lands: int,
) -> PillarScore:
    """Pillar 6: Hypergeometric color fixing, untapped ratio, land count vs eCMC, and draw."""
    eff_avg_cmc = lens_eval.effective_avg_cmc
    fast_mana_count = sum(
        c.quantity for c in mainboard if "fast_mana" in role_map.get(c.name or c.input_name, set())
    )
    ideal_lands = max(29.0, min(38.0, 31.5 + eff_avg_cmc * 1.4 - fast_mana_count * 0.6))
    land_diff = abs(total_lands - ideal_lands)
    land_pts = max(0.0, 3.0 - land_diff * 0.35)

    untapped_pts = min(2.2, untapped_ratio * 2.3)

    if color_fixing:
        avg_prob_t3 = sum(m.prob_1_by_turn_3 for m in color_fixing) / len(color_fixing)
        shortage_count = sum(1 for m in color_fixing if m.status == "shortage")
        fixing_pts = max(0.0, avg_prob_t3 * 2.8 - shortage_count * 0.85)
    else:
        avg_prob_t3 = 1.0
        shortage_count = 0
        fixing_pts = 2.6

    raw_draw_count = sum(
        c.quantity for c in mainboard if "draw" in role_map.get(c.name or c.input_name, set())
    )
    virtual_gy_draws = lens_eval.baseline_adjustments.get("self_mill_virtual_draws", 0.0)
    effective_draw_count = raw_draw_count + virtual_gy_draws

    draw_delta = lens_eval.baseline_adjustments.get("draw_target_delta", 0.0)
    draw_target = max(3.5, 9.0 + draw_delta)
    draw_pts = min(2.4, (effective_draw_count / draw_target) * 2.2)

    score = _clamp10(land_pts + untapped_pts + fixing_pts + draw_pts)
    contributors = [
        PillarContributor(
            name=f"Lands ({total_lands} vs ideal {ideal_lands:.1f})",
            impact=round(land_pts, 2),
            reason=f"Untapped land ratio is {untapped_ratio * 100:.0f}%.",
        ),
        PillarContributor(
            name="Hypergeometric Color Fixing",
            impact=round(fixing_pts, 2),
            reason=(
                f"Mean Turn-3 1-source probability {avg_prob_t3 * 100:.1f}%"
                + (f" ({shortage_count} color shortage)" if shortage_count else "")
            ),
        ),
        PillarContributor(
            name=f"Card Draw ({effective_draw_count:.1f} vs target {draw_target:.1f})",
            impact=round(draw_pts, 2),
            reason="Includes Command Zone Value adjustments and Graveyard virtual draw.",
        ),
    ]
    return PillarScore(
        key="mana_base_consistency",
        label="Mana Base & Consistency",
        score=score,
        weight=0.12,
        summary=(
            f"{total_lands} lands ({untapped_ratio * 100:.0f}% untapped), "
            f"{effective_draw_count:.1f} effective draw sources, "
            f"{shortage_count} color shortage(s)."
        ),
        formula="clamp(land_pts + untapped_pts + hypergeometric_fixing_pts + draw_pts, 0, 10)",
        contributors=contributors,
    )
