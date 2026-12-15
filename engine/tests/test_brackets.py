"""Unit tests for the December 2026 WotC Commander Brackets ruleset."""

from __future__ import annotations

from app.analyzer.brackets import evaluate_official_bracket, load_brackets_config
from app.combos.spellbook import ComboEntry, ComboLookupResponse, ComboPiece
from app.importers.models import ResolvedDeckCard


def _card(
    name: str, *, oracle_text: str = "", oracle_tags: list[str] | None = None
) -> ResolvedDeckCard:
    return ResolvedDeckCard(
        input_name=name,
        name=name,
        quantity=1,
        section="mainboard",
        resolved=True,
        match_method="exact_name",
        oracle_id=f"00000000-0000-4000-8000-{abs(hash(name)) % 10**12:012d}",
        oracle_text=oracle_text,
        oracle_tags=list(oracle_tags or []),
    )


def test_wotc_brackets_json_contains_59_game_changers_and_sol_ring_exempt() -> None:
    cfg = load_brackets_config()
    gc = cfg["game_changers"]
    counts = {cat: len(cards) for cat, cards in gc.items()}
    assert counts == {
        "permanent_fast_mana": 12,
        "tutors": 15,
        "disruption": 17,
        "resource_advantage": 11,
        "combo_pieces": 4,
    }
    assert sum(counts.values()) == 59
    assert "Sol Ring" in cfg["exempt_cards"]


def test_bracket_2_with_sol_ring_and_single_extra_turn() -> None:
    cards = [_card("Sol Ring"), _card("Arcane Signet"), _card("Time Warp")]
    report = evaluate_official_bracket(cards)
    assert report.official_bracket == 2
    assert report.allowed_in_bracket_1 is True
    assert report.game_changer_count == 0
    assert report.multi_extra_turn_intent is False


def test_bracket_3_allows_up_to_3_non_fast_mana_game_changers() -> None:
    cards = [
        _card("Sol Ring"),
        _card("Rhystic Study"),
        _card("Cyclonic Rift"),
        _card("Demonic Tutor"),
    ]
    report = evaluate_official_bracket(cards)
    assert report.official_bracket == 3
    assert report.bracket_name == "Clash"
    assert report.game_changer_count == 3
    assert report.permanent_fast_mana_count == 0


def test_bracket_4_triggers_on_permanent_fast_mana_over_3_gc_combos_or_turns() -> None:
    # Single Permanent Fast Mana Game Changer forces Bracket 4 in Dec 2026 ruleset
    pfm_report = evaluate_official_bracket([_card("Sol Ring"), _card("Ancient Tomb")])
    assert pfm_report.official_bracket == 4
    assert pfm_report.permanent_fast_mana_count == 1
    assert any(r.rule == "permanent_fast_mana_present" for r in pfm_report.reasons)

    # 4 non-PFM Game Changers -> Bracket 4
    four_gc = evaluate_official_bracket(
        [
            _card("Rhystic Study"),
            _card("Cyclonic Rift"),
            _card("Demonic Tutor"),
            _card("Smothering Tithe"),
        ]
    )
    assert four_gc.official_bracket == 4
    assert four_gc.game_changer_count == 4

    # 0 Game Changers + exact 2-card combo -> Bracket 4
    combos = ComboLookupResponse(
        deck_hash="abc",
        total_exact_combos=1,
        two_card_combos=[
            ComboEntry(
                id="combo-1",
                piece_count=2,
                pieces=[
                    ComboPiece(name="Heliod, Sun-Crowned"),
                    ComboPiece(name="Walking Ballista"),
                ],
                produces=["Win the game"],
            )
        ],
    )
    combo_report = evaluate_official_bracket(
        [_card("Heliod, Sun-Crowned"), _card("Walking Ballista")], combos=combos
    )
    assert combo_report.official_bracket == 4
    assert any(r.rule == "two_card_combo" for r in combo_report.reasons)

    # Multi-extra-turn intent (2+ extra turn spells) -> Bracket 4
    turns_report = evaluate_official_bracket([_card("Time Warp"), _card("Capture of Jingzhou")])
    assert turns_report.official_bracket == 4
    assert turns_report.multi_extra_turn_intent is True


def test_bracket_5_triggers_on_mld_over_6_gc_or_over_3_pfm() -> None:
    mld_report = evaluate_official_bracket([_card("Armageddon")])
    assert mld_report.official_bracket == 5
    assert mld_report.bracket_name == "Unlimited"
    assert mld_report.mass_land_denial_cards == ["Armageddon"]

    seven_gc = evaluate_official_bracket(
        [
            _card("Rhystic Study"),
            _card("Cyclonic Rift"),
            _card("Demonic Tutor"),
            _card("Vampiric Tutor"),
            _card("Smothering Tithe"),
            _card("Force of Will"),
            _card("The One Ring"),
        ]
    )
    assert seven_gc.official_bracket == 5
    assert any(r.rule == "game_changers_over_6" for r in seven_gc.reasons)

    four_pfm = evaluate_official_bracket(
        [
            _card("Ancient Tomb"),
            _card("Chrome Mox"),
            _card("Mox Diamond"),
            _card("Mana Vault"),
        ]
    )
    assert four_pfm.official_bracket == 5
    assert four_pfm.permanent_fast_mana_count == 4
    assert any(r.rule == "permanent_fast_mana_over_3" for r in four_pfm.reasons)
