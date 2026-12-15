from app.analyzer.combo_quality import evaluate_lines
from app.combos.spellbook import ComboLookupResponse
from app.simulator import Config
from benchmarks.research import known_line, study


def test_outlets_and_shared_pieces():
    data = known_line()
    win = evaluate_lines(data)[0].points
    mana = evaluate_lines(known_line("Infinite blue mana"))[0].points
    cards = evaluate_lines(known_line("Card advantage"))[0].points
    unknown = evaluate_lines(known_line("Unrecognized effect"))[0].points
    assert win > mana > cards > unknown == 0
    pair = data.two_card_combos[0]
    duplicate = pair.model_copy(deep=True)
    duplicate.pieces.reverse()
    data.two_card_combos.append(duplicate)
    assert len(evaluate_lines(data)) == 1
    duplicate.pieces[0].name = "Alternate"
    assert evaluate_lines(data)[1].points == win / 4
    duplicate.pieces[1].name = "Independent"
    assert evaluate_lines(data)[1].points == win / 2
    assert evaluate_lines(ComboLookupResponse(deck_hash="x", near_combos=[pair])) == []
    assert evaluate_lines(None) == []


def test_missing_requirements_are_not_wins():
    for field in ("missing_cards", "template_requirements"):
        data = known_line()
        setattr(data.two_card_combos[0], field, ["Extra requirement"])
        assert evaluate_lines(data) == []


def test_weight_contract_and_observed_reversal():
    rows = study(Config(1000))["decks"]
    for row in rows.values():
        assert not row["sim"]["displayed_vs_formula"]
        assert row["sim"]["residual"] == 0
    base = rows["cedh_blue_farm_base"]
    assert base["sim"]["power"] > rows["cedh_blue_farm_more_land"]["sim"]["power"]
    assert base["one_line"] > base["synthetic_nonwin"]
    a, b = base["largest_step"]
    assert b[2] - a[2] < 0.02
