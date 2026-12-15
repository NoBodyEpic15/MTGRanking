"""Unit tests for rule-based and override Commander Lens detection and evaluation."""

from __future__ import annotations

from app.importers.models import ResolvedDeckCard
from app.lenses import detect_commander_lenses, evaluate_deck_with_lenses


def _card(
    name: str,
    *,
    section: str = "mainboard",
    cmc: float = 2.0,
    mana_cost: str | None = "{1}{U}",
    type_line: str = "Artifact",
    oracle_text: str = "",
    colors: list[str] | None = None,
    color_identity: list[str] | None = None,
    keywords: list[str] | None = None,
    oracle_tags: list[str] | None = None,
    quantity: int = 1,
) -> ResolvedDeckCard:
    return ResolvedDeckCard(
        input_name=name,
        name=name,
        quantity=quantity,
        section=section,  # type: ignore[arg-type]
        resolved=True,
        match_method="exact_name",
        oracle_id=f"00000000-0000-4000-8000-{abs(hash(name)) % 10**12:012d}",
        mana_cost=mana_cost,
        cmc=cmc,
        type_line=type_line,
        oracle_text=oracle_text,
        colors=list(colors or []),
        color_identity=list(color_identity or []),
        keywords=list(keywords or []),
        legalities={"commander": "legal"},
        oracle_tags=list(oracle_tags or []),
    )


def _jace_commander() -> ResolvedDeckCard:
    return _card(
        "Jace, Multiverse Architect",
        section="commander",
        cmc=4.0,
        mana_cost="{2}{U}{U}",
        type_line="Legendary Planeswalker — Jace",
        oracle_text=(
            "+1: Draw two cards, then put a card from your hand on the bottom of your library.\n"
            "−3: Exile another target planeswalker or creature you control. "
            "Reveal cards from the top of your library until you reveal a creature "
            "or planeswalker card. Put that card onto the battlefield.\n"
            "Jace, Multiverse Architect can be your commander."
        ),
        colors=["U"],
        color_identity=["U"],
        oracle_tags=["polymorph", "topdeck-manipulation"],
    )


def test_jace_polymorph_lens_ecmc_enablers_and_dork_antisynergy() -> None:
    jace = _jace_commander()

    # Verify both overrides and rule detector agree on Jace.
    lenses_both = detect_commander_lenses([jace])
    assert len(lenses_both) == 1
    assert lenses_both[0].lens_type == "POLYMORPH_CHEAT_LENS"
    assert lenses_both[0].source == "both"

    # Verify rule detector alone (empty overrides) still detects Jace's Polymorph DNA.
    lenses_rule_only = detect_commander_lenses([jace], overrides={})
    assert [lens.lens_type for lens in lenses_rule_only] == ["POLYMORPH_CHEAT_LENS"]
    assert lenses_rule_only[0].source == "rule_detector"

    jin = _card(
        "Jin-Gitaxias, Core Augur",
        cmc=10.0,
        mana_cost="{8}{U}{U}",
        type_line="Legendary Creature — Phyrexian Praetor",
        oracle_text="Flash\nAt the beginning of your end step, draw seven cards.",
        colors=["U"],
        color_identity=["U"],
    )
    ugin = _card(
        "Ugin, the Spirit Dragon",
        cmc=8.0,
        mana_cost="{8}",
        type_line="Legendary Planeswalker — Ugin",
        oracle_text="+2: Ugin deals 3 damage to any target.",
    )
    shark_typhoon = _card(
        "Shark Typhoon",
        cmc=6.0,
        mana_cost="{5}{U}",
        type_line="Enchantment",
        oracle_text=(
            "Whenever you cast a noncreature spell, create an X/X blue Shark creature token."
        ),
        colors=["U"],
        color_identity=["U"],
        oracle_tags=["token-generator"],
    )
    brainstorm = _card(
        "Brainstorm",
        cmc=1.0,
        mana_cost="{U}",
        type_line="Instant",
        oracle_text="Draw three cards, then put two cards from your hand on top of your library.",
        colors=["U"],
        color_identity=["U"],
        oracle_tags=["topdeck-manipulation", "brainstorm"],
    )
    proteus_staff = _card(
        "Proteus Staff",
        cmc=3.0,
        mana_cost="{3}",
        type_line="Artifact",
        oracle_text=(
            "{2}{U}, {T}: Put target creature on the bottom of its owner's library. "
            "Reveal cards from the top of your library until you reveal a creature card."
        ),
        color_identity=["U"],
        oracle_tags=["polymorph"],
    )
    ornithopter_dork = _card(
        "Ornithopter of Paradise",
        cmc=2.0,
        mana_cost="{2}",
        type_line="Artifact Creature — Thopter",
        oracle_text="Flying\n{T}: Add one mana of any color.",
        oracle_tags=["mana-dork"],
    )
    llanowar_dork = _card(
        "Llanowar Elves",
        cmc=1.0,
        mana_cost="{G}",
        type_line="Creature — Elf Druid",
        oracle_text="{T}: Add {G}.",
        oracle_tags=["mana-dork"],
    )
    island = _card(
        "Island",
        cmc=0.0,
        mana_cost=None,
        type_line="Basic Land — Island",
        oracle_text="({T}: Add {U}.)",
        color_identity=["U"],
        quantity=35,
    )

    ev = evaluate_deck_with_lenses(
        [jace],
        [
            jin,
            ugin,
            shark_typhoon,
            brainstorm,
            proteus_staff,
            ornithopter_dork,
            llanowar_dork,
            island,
        ],
    )

    # High-CMC cheat targets lowered to eCMC 4.5 and credited as payoffs
    assert ev.card_adjustments["Jin-Gitaxias, Core Augur"].effective_cmc == 4.5
    assert ev.card_adjustments["Jin-Gitaxias, Core Augur"].role_classification == "payoff"
    assert ev.card_adjustments["Jin-Gitaxias, Core Augur"].synergy_delta > 0
    assert ev.card_adjustments["Ugin, the Spirit Dragon"].effective_cmc == 4.5
    assert ev.card_adjustments["Ugin, the Spirit Dragon"].role_classification == "payoff"

    # Non-creature token maker & topdeck manipulation credited as enablers; Proteus Staff multiplier
    assert ev.card_adjustments["Shark Typhoon"].role_classification == "enabler"
    assert ev.card_adjustments["Shark Typhoon"].synergy_delta > 0
    assert ev.card_adjustments["Brainstorm"].role_classification == "enabler"
    assert ev.card_adjustments["Proteus Staff"].role_classification == "multiplier"

    # Mana dorks / small creatures explicitly penalized as anti-synergy
    for dork_name in ("Ornithopter of Paradise", "Llanowar Elves"):
        adj = ev.card_adjustments[dork_name]
        assert adj.role_classification == "anti_synergy"
        assert adj.synergy_delta < 0
        assert adj.anti_synergy_reason is not None

    assert ev.effective_avg_cmc < ev.raw_avg_cmc


def test_winota_and_kaalia_polymorph_variants() -> None:
    winota = _card(
        "Winota, Joiner of Forces",
        section="commander",
        cmc=4.0,
        mana_cost="{2}{R}{W}",
        type_line="Legendary Creature — Human Warrior",
        oracle_text="Whenever a non-Human you control attacks, look at the top six cards...",
        colors=["R", "W"],
        color_identity=["R", "W"],
    )
    nonhuman_dork = _card(
        "Ornithopter",
        cmc=0.0,
        mana_cost="{0}",
        type_line="Artifact Creature — Thopter",
        oracle_text="Flying",
    )
    human_payoff = _card(
        "Blade Historian",
        cmc=4.0,
        mana_cost="{R/W}{R/W}{R/W}{R/W}",
        type_line="Creature — Human Cleric",
        oracle_text="Attacking creatures you control have double strike.",
    )
    big_human = _card(
        "Angrath's Marauders",
        cmc=7.0,
        mana_cost="{5}{R}{R}",
        type_line="Creature — Human Pirate",
        oracle_text="If a source you control would deal damage, it deals double that damage.",
    )
    winota_ev = evaluate_deck_with_lenses([winota], [nonhuman_dork, human_payoff, big_human])
    assert winota_ev.card_adjustments["Ornithopter"].role_classification == "enabler"
    assert winota_ev.card_adjustments["Angrath's Marauders"].effective_cmc == 4.0
    assert winota_ev.card_adjustments["Angrath's Marauders"].role_classification == "payoff"
    assert winota_ev.anti_synergies == []

    kaalia = _card(
        "Kaalia of the Vast",
        section="commander",
        cmc=4.0,
        mana_cost="{1}{W}{B}{R}",
        type_line="Legendary Creature — Human Cleric",
        oracle_text=(
            "Whenever Kaalia attacks, you may put an Angel, Demon, or Dragon "
            "from your hand onto the battlefield."
        ),
    )
    avacyn = _card(
        "Avacyn, Angel of Hope",
        cmc=8.0,
        mana_cost="{5}{W}{W}{W}",
        type_line="Legendary Creature — Angel",
        oracle_text="Flying, vigilance, indestructible",
    )
    kaalia_ev = evaluate_deck_with_lenses([kaalia], [avacyn])
    assert kaalia_ev.card_adjustments["Avacyn, Angel of Hope"].effective_cmc == 4.0
    assert kaalia_ev.card_adjustments["Avacyn, Angel of Hope"].role_classification == "payoff"


def test_graveyard_engine_lens_self_mill_and_hate_distinction() -> None:
    teval = _card(
        "Teval, the Balanced Scale",
        section="commander",
        cmc=4.0,
        mana_cost="{1}{B}{G}{U}",
        type_line="Legendary Creature — Spirit Dragon",
        oracle_text=(
            "Flying\n"
            "Whenever Teval attacks, mill three cards. Then you may return a land card from your "
            "graveyard to the battlefield tapped.\n"
            "Whenever one or more cards leave your graveyard, create a 2/2 black Zombie Druid."
        ),
        colors=["B", "G", "U"],
        color_identity=["B", "G", "U"],
    )
    stitcher = _card(
        "Stitcher's Supplier",
        cmc=1.0,
        mana_cost="{B}",
        type_line="Creature — Zombie",
        oracle_text="When Stitcher's Supplier enters or dies, mill three cards.",
        oracle_tags=["self-mill"],
    )
    rest_in_peace = _card(
        "Rest in Peace",
        cmc=2.0,
        mana_cost="{1}{W}",
        type_line="Enchantment",
        oracle_text="If a card would be put into a graveyard from anywhere, exile it instead.",
    )
    leyline_void = _card(
        "Leyline of the Void",
        cmc=4.0,
        mana_cost="{2}{B}{B}",
        type_line="Enchantment",
        oracle_text=(
            "If a card would be put into an opponent's graveyard from anywhere, "
            "exile it instead."
        ),
    )
    craterhoof = _card(
        "Craterhoof Behemoth",
        cmc=8.0,
        mana_cost="{5}{G}{G}{G}",
        type_line="Creature — Beast",
    )

    ev = evaluate_deck_with_lenses([teval], [stitcher, rest_in_peace, leyline_void, craterhoof])
    assert [lens.lens_type for lens in ev.active_lenses] == ["GRAVEYARD_ENGINE_LENS"]
    assert ev.card_adjustments["Stitcher's Supplier"].role_classification == "enabler"
    assert ev.baseline_adjustments["self_mill_virtual_draws"] > 0.0
    assert ev.card_adjustments["Craterhoof Behemoth"].effective_cmc == 6.0
    assert ev.card_adjustments["Rest in Peace"].role_classification == "anti_synergy"
    # One-sided opponent graveyard hate must NOT be flagged as anti-synergy.
    assert ev.card_adjustments["Leyline of the Void"].role_classification != "anti_synergy"


def test_cost_reduction_command_zone_value_and_stax_lenses() -> None:
    mizzix = _card(
        "Mizzix of the Izmagnus",
        section="commander",
        cmc=4.0,
        mana_cost="{2}{U}{R}",
        type_line="Legendary Creature — Goblin Wizard",
        oracle_text=(
            "Instant and sorcery spells you cast cost {1} less to cast "
            "for each experience counter."
        ),
    )
    big_draw = _card(
        "Blue Sun's Zenith",
        cmc=5.0,
        mana_cost="{2}{U}{U}{U}",
        type_line="Instant",
        colors=["U"],
    )
    mizzix_ev = evaluate_deck_with_lenses([mizzix], [big_draw])
    assert mizzix_ev.active_lenses[0].lens_type == "COST_REDUCTION_LENS"
    # Discounted by 2.5 but bounded below by 3 colored pips ({U}{U}{U})
    assert mizzix_ev.card_adjustments["Blue Sun's Zenith"].effective_cmc == 3.0

    tymna = _card(
        "Tymna the Weaver",
        section="commander",
        cmc=3.0,
        mana_cost="{1}{W}{B}",
        type_line="Legendary Creature — Human Cleric",
        oracle_text=(
            "At the beginning of your postcombat main phase, "
            "you may pay X life and draw X cards."
        ),
    )
    yuriko = _card(
        "Yuriko, the Tiger's Shadow",
        section="commander",
        cmc=3.0,
        mana_cost="{1}{U}{B}",
        type_line="Legendary Creature — Human Ninja",
        oracle_text=(
            "Commander ninjutsu {U}{B}\n"
            "Whenever a Ninja you control deals combat damage, reveal the top card."
        ),
    )
    evasive = _card(
        "Ornithopter",
        cmc=0.0,
        mana_cost="{0}",
        type_line="Artifact Creature — Thopter",
        keywords=["Flying"],
    )
    tymna_ev = evaluate_deck_with_lenses([tymna], [evasive])
    assert tymna_ev.baseline_adjustments["draw_target_delta"] < 0
    assert tymna_ev.card_adjustments["Ornithopter"].role_classification == "enabler"

    yuriko_ev = evaluate_deck_with_lenses([yuriko], [evasive])
    assert yuriko_ev.baseline_adjustments["draw_target_delta"] < -2.0

    gaaiv = _card(
        "Grand Arbiter Augustin IV",
        section="commander",
        cmc=4.0,
        mana_cost="{2}{W}{U}",
        type_line="Legendary Creature — Human Advisor",
        oracle_text=(
            "White spells you cast cost {1} less to cast.\n"
            "Blue spells you cast cost {1} less to cast.\n"
            "Spells your opponents cast cost {1} more to cast."
        ),
    )
    rule_of_law = _card(
        "Rule of Law",
        cmc=3.0,
        mana_cost="{2}{W}",
        type_line="Enchantment",
        oracle_text="Each player can cast only one spell each turn.",
        colors=["W"],
        oracle_tags=["stax", "rule-of-law"],
    )
    gaaiv_ev = evaluate_deck_with_lenses([gaaiv], [rule_of_law])
    lens_types = {lens.lens_type for lens in gaaiv_ev.active_lenses}
    assert {"STAX_CONTROL_LENS", "COST_REDUCTION_LENS"}.issubset(lens_types)
    assert gaaiv_ev.baseline_adjustments["stax_wincon_weight"] > 1.0
    assert gaaiv_ev.card_adjustments["Rule of Law"].synergy_delta > 0

    # Unlisted custom commander triggers rule detector via oracle text
    unlisted_gy = _card(
        "Homebrew Necromancer",
        section="commander",
        cmc=3.0,
        mana_cost="{1}{B}{G}",
        type_line="Legendary Creature — Elf Warlock",
        oracle_text=(
            "Whenever Homebrew Necromancer enters, mill four cards. "
            "You may cast creature spells from your graveyard."
        ),
    )
    unlisted_lenses = detect_commander_lenses([unlisted_gy])
    assert "GRAVEYARD_ENGINE_LENS" in {lens.lens_type for lens in unlisted_lenses}
