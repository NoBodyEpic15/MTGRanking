"""Unit tests for Static Analyzer, hypergeometric color math, Jace Polymorph & archetypes."""

from __future__ import annotations

from math import comb

from app.analyzer import SimulationMetricsInput, analyze_deck, hypergeometric_at_least
from app.combos.spellbook import ComboEntry, ComboLookupResponse, ComboPiece
from app.importers.models import ResolvedDeckCard


def _card(
    name: str,
    *,
    section: str = "mainboard",
    cmc: float = 2.0,
    mana_cost: str | None = "{1}{U}",
    type_line: str = "Instant",
    oracle_text: str = "",
    colors: list[str] | None = None,
    color_identity: list[str] | None = None,
    keywords: list[str] | None = None,
    oracle_tags: list[str] | None = None,
    edhrec_rank: int | None = 300,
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
        edhrec_rank=edhrec_rank,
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
            "Reveal cards from the top of your library until you reveal "
            "a creature or planeswalker.\n"
            "Jace, Multiverse Architect can be your commander."
        ),
        colors=["U"],
        color_identity=["U"],
        oracle_tags=["polymorph", "topdeck-manipulation"],
    )


def _build_optimized_jace_99() -> list[ResolvedDeckCard]:
    cards: list[ResolvedDeckCard] = [
        _card(
            "Island",
            cmc=0.0,
            mana_cost=None,
            type_line="Basic Land — Island",
            oracle_text="({T}: Add {U}.)",
            color_identity=["U"],
            quantity=33,
        ),
        _card(
            "Fountainport",
            cmc=0.0,
            mana_cost=None,
            type_line="Land",
            oracle_text="{T}: Add {C}.\n{3}, {T}: Create a 1/1 blue Fish creature token.",
            oracle_tags=["token-generator"],
        ),
        _card(
            "Urza's Saga",
            cmc=0.0,
            mana_cost=None,
            type_line="Enchantment Land — Urza's Saga",
            oracle_text="{2}, {T}: Create a 0/0 colorless Construct artifact creature token.",
            oracle_tags=["token-generator", "tutor"],
        ),
        # High-CMC polymorph payoffs (would wreck raw CMC, rescued by eCMC)
        _card(
            "Jin-Gitaxias, Core Augur",
            cmc=10.0,
            mana_cost="{8}{U}{U}",
            type_line="Legendary Creature — Praetor",
            colors=["U"],
            color_identity=["U"],
        ),
        _card(
            "Hullbreaker Horror",
            cmc=7.0,
            mana_cost="{5}{U}{U}",
            type_line="Creature — Kraken Horror",
            colors=["U"],
            color_identity=["U"],
        ),
        _card(
            "Nezahal, Primal Tide",
            cmc=7.0,
            mana_cost="{5}{U}{U}",
            type_line="Elder Dinosaur Creature",
            colors=["U"],
            color_identity=["U"],
        ),
        _card(
            "Consecrated Sphinx",
            cmc=6.0,
            mana_cost="{4}{U}{U}",
            type_line="Creature — Sphinx",
            colors=["U"],
            color_identity=["U"],
            oracle_text="Whenever an opponent draws a card, you may draw two cards.",
            oracle_tags=["draw"],
        ),
        _card(
            "Tidespout Tyrant",
            cmc=8.0,
            mana_cost="{5}{U}{U}{U}",
            type_line="Creature — Djinn",
            colors=["U"],
            color_identity=["U"],
        ),
        _card(
            "Ugin, the Spirit Dragon",
            cmc=8.0,
            mana_cost="{8}",
            type_line="Legendary Planeswalker — Ugin",
            oracle_tags=["sweeper"],
        ),
        _card(
            "Blightsteel Colossus",
            cmc=12.0,
            mana_cost="{12}",
            type_line="Artifact Creature — Golem",
            oracle_text="Trample, infect, indestructible",
        ),
        _card(
            "Portal to Phyrexia",
            cmc=9.0,
            mana_cost="{9}",
            type_line="Artifact",
            oracle_text="Each opponent sacrifices three creatures.",
            oracle_tags=["removal", "reanimate"],
        ),
        # Non-creature token enablers
        _card(
            "Shark Typhoon",
            cmc=6.0,
            mana_cost="{5}{U}",
            type_line="Enchantment",
            oracle_text=(
                "Whenever you cast a noncreature spell, "
                "create an X/X blue Shark creature token."
            ),
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["token-generator"],
        ),
        _card(
            "Chrome Host Seedshark",
            cmc=3.0,
            mana_cost="{2}{U}",
            type_line="Enchantment",
            oracle_text="Create a 0/0 Incubator token.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["token-generator"],
        ),
        _card(
            "Retrofitter Foundry",
            cmc=1.0,
            mana_cost="{1}",
            type_line="Artifact",
            oracle_text="{3}: Create a 1/1 Servo token.",
            oracle_tags=["token-generator"],
        ),
        _card(
            "Hard Evidence",
            cmc=1.0,
            mana_cost="{U}",
            type_line="Sorcery",
            oracle_text="Create a 0/3 blue Crab creature token. Investigate.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["token-generator"],
        ),
        _card(
            "Talrand's Invocation",
            cmc=4.0,
            mana_cost="{2}{U}{U}",
            type_line="Sorcery",
            oracle_text="Create two 2/2 blue Drake creature tokens.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["token-generator"],
        ),
        _card(
            "Occult Epiphany",
            cmc=4.0,
            mana_cost="{3}{U}",
            type_line="Instant",
            oracle_text=(
                "Draw X cards, then discard X cards. "
                "Create that many 1/1 white Spirit creature tokens."
            ),
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["token-generator", "draw"],
        ),
        # Topdeck & library manipulation + redundant polymorphs
        _card(
            "Brainstorm",
            cmc=1.0,
            mana_cost="{U}",
            type_line="Instant",
            oracle_text=(
                "Draw three cards, then put two cards from your hand "
                "on top of your library."
            ),
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["topdeck-manipulation", "draw"],
        ),
        _card(
            "Scroll Rack",
            cmc=2.0,
            mana_cost="{2}",
            type_line="Artifact",
            oracle_text="Put those cards on top of your library.",
            oracle_tags=["topdeck-manipulation"],
        ),
        _card(
            "Sensei's Divining Top",
            cmc=1.0,
            mana_cost="{1}",
            type_line="Artifact",
            oracle_text=(
                "Look at the top three cards of your library, "
                "then put them back in any order."
            ),
            oracle_tags=["topdeck-manipulation"],
        ),
        _card(
            "See Beyond",
            cmc=2.0,
            mana_cost="{1}{U}",
            type_line="Sorcery",
            oracle_text="Draw two cards, then put a card from your hand on top of your library.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["topdeck-manipulation", "draw"],
        ),
        _card(
            "Proteus Staff",
            cmc=3.0,
            mana_cost="{3}",
            type_line="Artifact",
            oracle_text=(
                "Reveal cards from the top of your library until you reveal a creature card."
            ),
            color_identity=["U"],
            oracle_tags=["polymorph"],
        ),
        _card(
            "Polymorph",
            cmc=4.0,
            mana_cost="{3}{U}",
            type_line="Sorcery",
            oracle_text=(
                "Reveal cards from the top of your library until you reveal a creature card."
            ),
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["polymorph"],
        ),
        # Ramp & fast mana (non-creature)
        _card(
            "Sol Ring",
            cmc=1.0,
            mana_cost="{1}",
            type_line="Artifact",
            oracle_text="{T}: Add {C}{C}.",
            oracle_tags=["fast-mana", "ramp"],
            edhrec_rank=1,
        ),
        _card(
            "Arcane Signet",
            cmc=2.0,
            mana_cost="{2}",
            type_line="Artifact",
            oracle_text="{T}: Add one mana of any color in your commander's color identity.",
            oracle_tags=["ramp"],
            edhrec_rank=2,
        ),
        _card(
            "Thought Vessel",
            cmc=2.0,
            mana_cost="{2}",
            type_line="Artifact",
            oracle_text="{T}: Add {C}.",
            oracle_tags=["ramp"],
        ),
        _card(
            "Mind Stone",
            cmc=2.0,
            mana_cost="{2}",
            type_line="Artifact",
            oracle_text="{T}: Add {C}.",
            oracle_tags=["ramp", "draw"],
        ),
        _card(
            "Fellwar Stone",
            cmc=2.0,
            mana_cost="{2}",
            type_line="Artifact",
            oracle_text="{T}: Add one mana of any color.",
            oracle_tags=["ramp"],
        ),
        _card(
            "Sapphire Medallion",
            cmc=2.0,
            mana_cost="{2}",
            type_line="Artifact",
            oracle_text="Blue spells you cast cost {1} less to cast.",
            oracle_tags=["ramp"],
        ),
        # Interaction, protection, and draw
        _card(
            "Counterspell",
            cmc=2.0,
            mana_cost="{U}{U}",
            type_line="Instant",
            oracle_text="Counter target spell.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["counterspell"],
        ),
        _card(
            "Swan Song",
            cmc=1.0,
            mana_cost="{U}",
            type_line="Instant",
            oracle_text="Counter target enchantment, instant, or sorcery spell.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["counterspell"],
        ),
        _card(
            "Negate",
            cmc=2.0,
            mana_cost="{1}{U}",
            type_line="Instant",
            oracle_text="Counter target noncreature spell.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["counterspell"],
        ),
        _card(
            "An Offer You Can't Refuse",
            cmc=1.0,
            mana_cost="{U}",
            type_line="Instant",
            oracle_text="Counter target noncreature spell.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["counterspell"],
        ),
        _card(
            "Pongify",
            cmc=1.0,
            mana_cost="{U}",
            type_line="Instant",
            oracle_text="Destroy target creature.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["removal"],
        ),
        _card(
            "Rapid Hybridization",
            cmc=1.0,
            mana_cost="{U}",
            type_line="Instant",
            oracle_text="Destroy target creature.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["removal"],
        ),
        _card(
            "Reality Shift",
            cmc=2.0,
            mana_cost="{1}{U}",
            type_line="Instant",
            oracle_text="Exile target creature.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["removal"],
        ),
        _card(
            "Resculpt",
            cmc=2.0,
            mana_cost="{1}{U}",
            type_line="Instant",
            oracle_text="Exile target artifact or creature.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["removal"],
        ),
        _card(
            "Evacuation",
            cmc=5.0,
            mana_cost="{3}{U}{U}",
            type_line="Instant",
            oracle_text="Return all creatures to their owners' hands.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["sweeper"],
        ),
        _card(
            "Aetherize",
            cmc=4.0,
            mana_cost="{3}{U}",
            type_line="Instant",
            oracle_text="Return all attacking creatures to their owners' hands.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["sweeper"],
        ),
        _card(
            "Slip Out the Back",
            cmc=1.0,
            mana_cost="{U}",
            type_line="Instant",
            oracle_text="Target creature phases out.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["protection"],
        ),
        _card(
            "Lightning Greaves",
            cmc=2.0,
            mana_cost="{2}",
            type_line="Artifact — Equipment",
            oracle_text="Equipped creature gains shroud and haste.",
            oracle_tags=["protection"],
        ),
        _card(
            "Ponder",
            cmc=1.0,
            mana_cost="{U}",
            type_line="Sorcery",
            oracle_text="Look at the top three cards... Draw a card.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["draw"],
        ),
        _card(
            "Preordain",
            cmc=1.0,
            mana_cost="{U}",
            type_line="Sorcery",
            oracle_text="Scry 2, then draw a card.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["draw"],
        ),
        _card(
            "Fact or Fiction",
            cmc=4.0,
            mana_cost="{3}{U}",
            type_line="Instant",
            oracle_text="Reveal top five... draw.",
            colors=["U"],
            color_identity=["U"],
            oracle_tags=["draw"],
        ),
    ]
    # Pad remaining slots up to 99 with cheap blue cantrips/interaction so totals match 99.
    current_count = sum(c.quantity for c in cards)
    for i in range(1, 99 - current_count + 1):
        cards.append(
            _card(
                f"Opt Variant #{i}",
                cmc=1.0,
                mana_cost="{U}",
                type_line="Instant",
                oracle_text="Scry 1. Draw a card.",
                colors=["U"],
                color_identity=["U"],
                oracle_tags=["draw"],
            )
        )
    return cards


def test_hypergeometric_at_least_exact_math() -> None:
    expected = 1.0 - comb(69, 10) / comb(99, 10)
    assert abs(hypergeometric_at_least(99, 30, 10, 1) - round(expected, 4)) < 1e-4
    assert hypergeometric_at_least(99, 0, 10, 1) == 0.0
    assert hypergeometric_at_least(10, 5, 10, 5) == 1.0


def test_jace_polymorph_optimized_vs_diluted_with_dorks() -> None:
    jace = _jace_commander()
    optimized_99 = _build_optimized_jace_99()
    opt_report = analyze_deck([jace], optimized_99, deck_name="Optimized Jace Polymorph")

    assert opt_report.official_bracket.official_bracket == 2
    assert opt_report.active_lenses[0].lens_type == "POLYMORPH_CHEAT_LENS"
    assert opt_report.effective_avg_cmc < opt_report.raw_avg_cmc
    assert opt_report.anti_synergies == []
    assert opt_report.deckbuilding_score >= 75.0

    # Replace 4 cantrips with 4 small mana dorks -> must trigger explicit anti-synergy penalties!
    dorks = [
        _card(
            "Silver Myr",
            cmc=2.0,
            mana_cost="{2}",
            type_line="Artifact Creature — Myr",
            oracle_text="{T}: Add {U}.",
            oracle_tags=["mana-dork"],
        ),
        _card(
            "Ornithopter of Paradise",
            cmc=2.0,
            mana_cost="{2}",
            type_line="Artifact Creature — Thopter",
            oracle_text="{T}: Add one mana of any color.",
            oracle_tags=["mana-dork"],
        ),
        _card(
            "Deranged Assistant",
            cmc=2.0,
            mana_cost="{1}{U}",
            type_line="Creature — Human Wizard",
            oracle_text="{T}, Mill a card: Add {C}.",
            oracle_tags=["mana-dork"],
        ),
        _card(
            "Sea Scryer",
            cmc=2.0,
            mana_cost="{1}{U}",
            type_line="Creature — Merfolk Wizard",
            oracle_text="{T}: Add {C}.",
            oracle_tags=["mana-dork"],
        ),
    ]
    diluted_99 = optimized_99[:-4] + dorks
    diluted_report = analyze_deck([jace], diluted_99, deck_name="Diluted Jace Polymorph")

    flagged_names = {c.name for c in diluted_report.anti_synergies}
    assert flagged_names == {
        "Silver Myr",
        "Ornithopter of Paradise",
        "Deranged Assistant",
        "Sea Scryer",
    }
    assert any(s.category == "anti_synergy" for s in diluted_report.improvements)

    opt_synergy = next(p.score for p in opt_report.pillars if p.key == "synergy")
    dil_synergy = next(p.score for p in diluted_report.pillars if p.key == "synergy")
    assert dil_synergy < opt_synergy
    assert diluted_report.deckbuilding_score < opt_report.deckbuilding_score


def test_over_bracketed_mismatch_and_cedh_power_separation() -> None:
    # Weak battlecruiser deck carrying a stray Ancient Tomb -> Official Bracket 4, Effective <= 3
    vanilla_cmd = _card(
        "Isamaru, Hound of Konda",
        section="commander",
        cmc=1.0,
        mana_cost="{W}",
        type_line="Legendary Creature — Hound",
        colors=["W"],
        color_identity=["W"],
    )
    casual_99 = [
        _card(
            "Plains",
            cmc=0.0,
            mana_cost=None,
            type_line="Basic Land — Plains",
            oracle_text="({T}: Add {W}.)",
            color_identity=["W"],
            quantity=34,
        ),
        _card(
            "Ancient Tomb",
            cmc=0.0,
            mana_cost=None,
            type_line="Land",
            oracle_text="{T}: Add {C}{C}. Ancient Tomb deals 2 damage to you.",
        ),
    ]
    for i in range(1, 65):
        casual_99.append(
            _card(
                f"Savannah Lions #{i}",
                cmc=4.0,
                mana_cost="{3}{W}",
                type_line="Creature — Cat",
                colors=["W"],
                color_identity=["W"],
                edhrec_rank=9000,
            )
        )
    casual_report = analyze_deck([vanilla_cmd], casual_99)
    assert casual_report.official_bracket.official_bracket == 4
    assert casual_report.effective_bracket <= 3
    assert casual_report.mismatch_alert.direction == "over_bracketed"
    assert any(s.category == "bracket_compliance" for s in casual_report.improvements)

    # High-power / cEDH Tymna + Kraum list with fast mana, tutors, free interaction, 2-card combo
    tymna = _card(
        "Tymna the Weaver",
        section="commander",
        cmc=3.0,
        mana_cost="{1}{W}{B}",
        type_line="Legendary Creature — Human Cleric",
        oracle_text="Partner\nWhenever...",
        color_identity=["W", "B"],
    )
    kraum = _card(
        "Kraum, Ludevic's Opus",
        section="commander",
        cmc=5.0,
        mana_cost="{3}{U}{R}",
        type_line="Legendary Creature — Zombie Horror",
        oracle_text="Partner\nWhenever an opponent casts...",
        color_identity=["U", "R"],
    )
    cedh_99 = [
        _card(
            "Command Tower",
            cmc=0.0,
            mana_cost=None,
            type_line="Land",
            oracle_text="Add one mana of any color in your commander's color identity.",
            quantity=28,
        ),
        _card(
            "Ancient Tomb",
            cmc=0.0,
            mana_cost=None,
            type_line="Land",
            oracle_text="{T}: Add {C}{C}.",
            oracle_tags=["fast-mana"],
        ),
        _card(
            "Chrome Mox",
            cmc=0.0,
            mana_cost="{0}",
            type_line="Artifact",
            oracle_text="Add one mana...",
            oracle_tags=["fast-mana", "ramp"],
            edhrec_rank=15,
        ),
        _card(
            "Mox Diamond",
            cmc=0.0,
            mana_cost="{0}",
            type_line="Artifact",
            oracle_text="Add one mana of any color.",
            oracle_tags=["fast-mana", "ramp"],
            edhrec_rank=25,
        ),
        _card(
            "Mana Vault",
            cmc=1.0,
            mana_cost="{1}",
            type_line="Artifact",
            oracle_text="{T}: Add {C}{C}{C}.",
            oracle_tags=["fast-mana", "ramp"],
            edhrec_rank=30,
        ),
        _card(
            "Sol Ring",
            cmc=1.0,
            mana_cost="{1}",
            type_line="Artifact",
            oracle_text="{T}: Add {C}{C}.",
            oracle_tags=["fast-mana", "ramp"],
            edhrec_rank=1,
        ),
        _card(
            "Demonic Tutor",
            cmc=2.0,
            mana_cost="{1}{B}",
            type_line="Sorcery",
            oracle_text="Search your library for a card.",
            oracle_tags=["tutor"],
            edhrec_rank=5,
        ),
        _card(
            "Vampiric Tutor",
            cmc=1.0,
            mana_cost="{B}",
            type_line="Instant",
            oracle_text="Search your library for a card.",
            oracle_tags=["tutor"],
            edhrec_rank=8,
        ),
        _card(
            "Mystical Tutor",
            cmc=1.0,
            mana_cost="{U}",
            type_line="Instant",
            oracle_text="Search your library for an instant or sorcery.",
            oracle_tags=["tutor"],
            edhrec_rank=20,
        ),
        _card(
            "Enlightened Tutor",
            cmc=1.0,
            mana_cost="{W}",
            type_line="Instant",
            oracle_text="Search your library for an artifact or enchantment.",
            oracle_tags=["tutor"],
            edhrec_rank=22,
        ),
        _card(
            "Force of Will",
            cmc=5.0,
            mana_cost="{3}{U}{U}",
            type_line="Instant",
            oracle_text="You may exile a blue card from your hand rather than pay...",
            oracle_tags=["counterspell", "free-spell"],
            edhrec_rank=40,
        ),
        _card(
            "Fierce Guardianship",
            cmc=3.0,
            mana_cost="{2}{U}",
            type_line="Instant",
            oracle_text=(
                "If you control a commander, you may cast this spell without paying "
                "its mana cost. Counter target noncreature spell."
            ),
            oracle_tags=["counterspell", "free-spell"],
            edhrec_rank=18,
        ),
        _card(
            "Rhystic Study",
            cmc=3.0,
            mana_cost="{2}{U}",
            type_line="Enchantment",
            oracle_text="Whenever an opponent casts a spell, you may draw a card.",
            oracle_tags=["draw", "draw-engine"],
            edhrec_rank=4,
        ),
        _card(
            "Mystic Remora",
            cmc=1.0,
            mana_cost="{U}",
            type_line="Enchantment",
            oracle_text="Whenever an opponent casts a noncreature spell, you may draw a card.",
            oracle_tags=["draw"],
            edhrec_rank=35,
        ),
        _card(
            "Swords to Plowshares",
            cmc=1.0,
            mana_cost="{W}",
            type_line="Instant",
            oracle_text="Exile target creature.",
            oracle_tags=["removal"],
            edhrec_rank=3,
        ),
        _card(
            "Swan Song",
            cmc=1.0,
            mana_cost="{U}",
            type_line="Instant",
            oracle_text="Counter target spell.",
            oracle_tags=["counterspell"],
            edhrec_rank=19,
        ),
        _card(
            "Thassa's Oracle",
            cmc=2.0,
            mana_cost="{U}{U}",
            type_line="Creature",
            oracle_text="You win the game.",
            colors=["U"],
            edhrec_rank=12,
        ),
        _card(
            "Demonic Consultation",
            cmc=1.0,
            mana_cost="{B}",
            type_line="Instant",
            oracle_text="Exile...",
            colors=["B"],
            edhrec_rank=24,
        ),
    ]
    for i in range(1, 54):
        cedh_99.append(
            _card(
                f"Low CMC Staple #{i}",
                cmc=1.0,
                mana_cost="{U}",
                type_line="Instant",
                oracle_text="Counter target spell or draw a card.",
                colors=["U"],
                oracle_tags=["draw", "removal"] if i % 2 == 0 else ["counterspell"],
                edhrec_rank=120,
            )
        )
    cedh_combos = ComboLookupResponse(
        deck_hash="cedh",
        total_exact_combos=1,
        two_card_combos=[
            ComboEntry(
                id="742-1295",
                piece_count=2,
                pieces=[
                    ComboPiece(name="Thassa's Oracle"),
                    ComboPiece(name="Demonic Consultation"),
                ],
                produces=["Win the game"],
            )
        ],
    )
    cedh_report = analyze_deck([tymna, kraum], cedh_99, combos=cedh_combos)
    assert cedh_report.power_rating >= 8.0
    assert cedh_report.effective_bracket >= 4
    assert cedh_report.official_bracket.official_bracket == 5
    assert cedh_report.power_rating > casual_report.power_rating + 3.0


def test_simulation_metrics_hook_and_color_shortage_detection() -> None:
    jace = _jace_commander()
    shortage_deck = [
        _card(
            "Wastes",
            cmc=0.0,
            mana_cost=None,
            type_line="Basic Land",
            oracle_text="{T}: Add {C}.",
            quantity=28,
        ),
        _card(
            "Island",
            cmc=0.0,
            mana_cost=None,
            type_line="Basic Land — Island",
            oracle_text="({T}: Add {U}.)",
            color_identity=["U"],
            quantity=6,
        ),
    ]
    for i in range(1, 20):
        shortage_deck.append(
            _card(
                f"Double Blue Spell #{i}",
                cmc=2.0,
                mana_cost="{U}{U}",
                type_line="Instant",
                oracle_text="Counter target spell.",
                colors=["U"],
                color_identity=["U"],
                oracle_tags=["counterspell"],
            )
        )

    fast_sim = SimulationMetricsInput(
        iterations=1000,
        avg_mana_t2=2.5,
        avg_mana_t3=4.4,
        avg_mana_t4=6.1,
        avg_mana_t5=7.8,
        avg_commander_cast_turn=3.1,
        avg_lens_payoff_turn=3.8,
        avg_combo_assembly_turn=4.5,
    )
    slow_sim = SimulationMetricsInput(
        iterations=1000,
        avg_mana_t2=1.4,
        avg_mana_t3=2.3,
        avg_mana_t4=3.2,
        avg_mana_t5=4.1,
        avg_commander_cast_turn=5.8,
        avg_lens_payoff_turn=7.0,
    )

    fast_report = analyze_deck([jace], shortage_deck, simulation_metrics=fast_sim)
    slow_report = analyze_deck([jace], shortage_deck, simulation_metrics=slow_sim)

    assert fast_report.used_simulation is True
    fast_speed = next(p for p in fast_report.pillars if p.key == "effective_speed")
    slow_speed = next(p for p in slow_report.pillars if p.key == "effective_speed")
    assert fast_speed.used_simulation is True
    assert fast_speed.score > slow_speed.score

    assert len(fast_report.color_fixing) == 1
    assert fast_report.color_fixing[0].color == "U"
    assert fast_report.color_fixing[0].status == "shortage"
    assert any(s.category == "mana_base" for s in fast_report.improvements)
