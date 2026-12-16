"""Profile reuse must be transparent to deck analysis."""

import gzip
import json

import pytest

from app.card_intel import knowledge, signals
from app.card_intel.scryfall_parser import normalize_scryfall_card
from app.config import get_settings
from benchmarks.build_profiles import build
from benchmarks.check_profiles import verify


@pytest.fixture(autouse=True)
def reset(monkeypatch):
    monkeypatch.setattr(get_settings(), "profile_snapshot_path", "")
    knowledge.lookup.cache_clear()
    knowledge.load_snapshot.cache_clear()
    yield
    knowledge.lookup.cache_clear()
    knowledge.load_snapshot.cache_clear()


def test_keys_and_mutations_are_deck_independent():
    card = dict(name="Test", type_line="Artifact", oracle_text="{T}: Add {G}.")
    first = signals.profile(card, True)
    first.colors_produced.clear()
    first.signals.clear()
    second = signals.profile(dict(card, quantity=2, prices={"usd": "12.00"}))
    assert not second.commander and second.colors_produced == ["G"] and second.signals
    assert knowledge.lookup.cache_info().hits == 1
    assert signals.profile(dict(card, oracle_text="{T}: Add {U}.")).colors_produced == ["U"]
    assert knowledge.lookup.cache_info().misses == 2


def test_face_edits_invalidate_but_images_do_not():
    face = dict(name="A", type_line="Land", oracle_text="{T}: Add {R}.")
    data = dict(name="A // B", layout="modal_dfc", card_faces=[face, dict(face, name="B")])
    before = knowledge.canonical(data)
    face["image_uris"] = {"normal": "image"}
    assert before == knowledge.canonical(data)
    face["oracle_text"] = "{T}: Add {C}."
    assert before != knowledge.canonical(data)


def test_load_snapshot_and_reject_wrong_rules(tmp_path, monkeypatch):
    raw = dict(name="Market", oracle_id="test", type_line="Artifact", oracle_text="Draw a card.")
    src, dst = tmp_path / "oracle.gz", tmp_path / "cache.gz"
    with gzip.open(src, "wt") as f:
        print(json.dumps(raw), json.dumps(raw), sep="\n", file=f)
    assert build(src, dst) == 1
    assert verify(src, dst) == 2
    monkeypatch.setattr(get_settings(), "profile_snapshot_path", str(dst))
    card = normalize_scryfall_card(raw)
    expected = signals.extract_profile(card)
    monkeypatch.setattr(signals, "extract_profile", lambda _: pytest.fail("unexpected extraction"))
    assert signals.profile(card) == expected
    knowledge.load_snapshot.cache_clear()
    monkeypatch.setattr(knowledge, "revision", lambda: "new rules")
    assert knowledge.load_snapshot(str(dst)) == {}


def test_incomplete_build_preserves_previous_snapshot(tmp_path):
    src, dst = tmp_path / "oracle.gz", tmp_path / "cache.gz"
    dst.write_bytes(b"previous")
    with gzip.open(src, "wt") as f:
        f.write("not json")
    with pytest.raises(ValueError):
        build(src, dst)
    assert dst.read_bytes() == b"previous"
    assert knowledge.load_snapshot(str(dst)) == {}
    assert knowledge.load_snapshot(str(tmp_path / "missing")) == {}
    with pytest.raises(ValueError):
        build(src, src)
