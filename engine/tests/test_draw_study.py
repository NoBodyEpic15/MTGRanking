import pytest

from benchmarks.draw_methods import DrawNB, classify, grammar
from benchmarks.draw_study import export, fingerprint, score, summarize, train


@pytest.mark.parametrize(
    "text,answer",
    [
        ("Target player draws two cards.", "target_player"),
        ("Each player draws a card.", "each_player"),
        ("Each opponent draws two cards.", "excluded"),
        ("Whenever an opponent draws a card, you may draw a card.", "controller"),
        ("If you would draw a card, draw two cards instead.", "excluded"),
        ("Whenever you draw a card, you gain 1 life.", None),
        ('Investigate. (Create a Clue with "Sacrifice this token: Draw a card.")', "absent"),
        ("At the beginning of each player's draw step, that player draws a card.", "active_player"),
    ],
)
def test_recipient(text, answer):
    assert grammar(text) == answer


def test_same_template_cannot_train_its_own_fold():
    dev = {
        "a": ({}, "Draw two cards.", True),
        "b": ({}, "Draw three cards.", True),
        "c": ({}, "Flying", False),
    }
    with pytest.raises(ValueError, match="Both classes"):
        train(dev, fingerprint("Draw X cards."))


def test_hybrid_respects_clear_exclusion():
    model = DrawNB([("Each opponent draws two cards.", True), ("Trample", False)])
    text = "Each opponent draws two cards."
    assert model.predict(text)
    assert not classify({"name": "A", "oracle_text": text}, text, model)["hybrid"]


def test_abstention_counts_in_recall():
    stats = summarize([(True, dict.fromkeys(("baseline", "grammar", "ml", "hybrid")))])["grammar"]
    assert stats["recall"] == 0 and stats["precision"] is None
    assert stats["unknown_positive"] == 1 and stats["correct"] == 0


def test_blind_export_and_reconciliation():
    dev = {"a": ({}, "Draw two cards.", True), "b": ({}, "Flying", False)}
    card = {"name": "Fixture", "oracle_text": "Target player draws a card."}
    blind = {"uid": (card, card["oracle_text"])}
    answers = export(blind)
    assert set(answers[0]) == {"id", "name", "front", "label", "notes"}
    with pytest.raises(ValueError):
        score(dev, blind, answers)
    answers[0]["label"] = True
    assert score(dev, blind, answers)["grammar"]["tp"] == 1
    with pytest.raises(ValueError):
        score(dev, blind, answers * 2)
    answers[0]["front"] = "Modified"
    with pytest.raises(ValueError):
        score(dev, blind, answers)


def test_review_manifest_is_blind_and_matches_snapshot():
    import csv

    from benchmarks.draw_study import ROOT

    with (ROOT / "draw_review.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len({row["id"] for row in rows}) == 100
    assert all(not row["label"] and not row["notes"] for row in rows)


def test_scored_csv_checks_identity_and_hash(tmp_path):
    import hashlib

    from benchmarks.draw_study import read_answers

    path = tmp_path / "answers.csv"
    digest = hashlib.sha256(b"Flying").hexdigest()
    path.write_text(f"id,name,front_sha256,label,notes\nfoo,Example,{digest},false,\n")
    assert read_answers(path, {"foo": ({}, "Flying")})[0]["label"] is False
    with pytest.raises(ValueError):
        read_answers(path, {"foo": ({}, "Modified")})
