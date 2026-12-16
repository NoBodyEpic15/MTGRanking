"""Unit and integration API tests for `/api/v1/samples`, `/api/v1/analyze`, and Goldfish wiring."""

from __future__ import annotations

import time

import httpx
import pytest
from fastapi.testclient import TestClient

from app.analyzer import analyze_deck
from app.api.analyze import (
    get_analyze_card_catalog,
    get_analyze_http_client,
    get_analyze_spellbook_client,
)
from app.api.samples import get_sample_card_catalog, get_sample_deck
from app.combos.spellbook import (
    ComboEntry,
    ComboLookupResponse,
    ComboPiece,
    SpellbookLookupError,
    compute_deck_hash,
)
from app.importers.resolver import CardResolver
from app.main import app, create_app


class _StubSpellbookClient:
    """Offline Commander Spellbook stub returning canned combo results."""

    def find_combos(
        self,
        *,
        mainboard: list[str],
        commanders: list[str],
        bypass_cache: bool = False,  # noqa: ARG002
    ) -> ComboLookupResponse:
        deck_hash = compute_deck_hash(mainboard=mainboard, commanders=commanders)
        main_set = {name.lower() for name in mainboard}

        two_card: list[ComboEntry] = []
        if "thassa's oracle" in main_set and "demonic consultation" in main_set:
            two_card.append(
                ComboEntry(
                    id="oracle-consult",
                    piece_count=2,
                    pieces=[
                        ComboPiece(name="Thassa's Oracle", is_in_deck=True),
                        ComboPiece(name="Demonic Consultation", is_in_deck=True),
                    ],
                    uses_commander=False,
                    identity="ub",
                    mana_needed="{U}{U}{B}",
                    produces=["Win the game"],
                    description="Cast Thassa's Oracle and exile library with Demonic Consultation.",
                )
            )

        return ComboLookupResponse(
            deck_hash=deck_hash,
            cached=False,
            total_exact_combos=len(two_card),
            total_near_combos=0,
            commander_combo_count=0,
            two_card_combos=two_card,
        )


class _FailingSpellbookClient:
    """Stub simulating an unreachable Commander Spellbook upstream API."""

    def find_combos(
        self,
        *,
        mainboard: list[str],  # noqa: ARG002
        commanders: list[str],  # noqa: ARG002
        bypass_cache: bool = False,  # noqa: ARG002
    ) -> ComboLookupResponse:
        raise SpellbookLookupError("Commander Spellbook timed out after 5s")


@pytest.fixture()
def offline_client() -> TestClient:
    """TestClient wired to the offline sample catalog and offline Spellbook stub."""
    app.dependency_overrides[get_analyze_card_catalog] = lambda: get_sample_card_catalog()
    app.dependency_overrides[get_analyze_spellbook_client] = lambda: _StubSpellbookClient()
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def _assert_valid_simulation_payload(sim: dict) -> None:
    assert sim["iterations"] == 1000
    assert sim["turns"] == 10
    assert sim["seed"] == 42
    assert 0.0 <= sim["keepable_hand_rate"] <= 1.0
    assert 0.0 <= sim["mana_screw_rate"] <= 1.0
    assert 0.0 <= sim["mana_flood_rate"] <= 1.0
    assert 0.0 <= sim["commander_cast_rate"] <= 1.0
    assert sim["lens_payoff_rate"] is None or 0.0 <= sim["lens_payoff_rate"] <= 1.0
    assert sim["avg_combo_assembly_turn"] is None
    assert sim["color_hit_rate_t3"] is None

    for event, rate in (("commander_event", "commander_cast_rate"),
                        ("payoff_event", "lens_payoff_rate")):
        curve = sim[event]
        if sim[rate] is None:
            assert curve is None
            continue
        checkpoints = curve["checkpoints"]
        assert curve["horizon"] == sim["turns"] == len(checkpoints)
        assert [p["turn"] for p in checkpoints] == list(range(1, sim["turns"] + 1))
        rates = [p["rate"] for p in checkpoints]
        assert rates == sorted(rates)
        assert rates[-1] == pytest.approx(sim[rate])
        assert curve["waiting_turns"] == pytest.approx(sum(1 - r for r in rates))
        assert curve["median_turn"] == next(
            (p["turn"] for p in checkpoints if p["rate"] >= 0.5), None
        )
        assert all(0 <= p["ci_low"] <= p["rate"] <= p["ci_high"] <= 1 for p in checkpoints)

    points = sim["mana_by_turn"]
    assert len(points) == 10
    for idx, point in enumerate(points, start=1):
        assert point["turn"] == idx
        assert point["avg_mana"] >= 0.0
        assert point["p25_mana"] is not None
        assert point["p75_mana"] is not None
        assert 0.0 <= point["p25_mana"] <= point["p75_mana"]


def _compute_static_reference_power(sample_id: str) -> float:
    sample = get_sample_deck(sample_id)
    assert sample is not None
    resolver = CardResolver(get_sample_card_catalog())
    commanders, mainboard, _, _ = resolver.resolve_deck(sample.to_parsed_deck())
    combos = _StubSpellbookClient().find_combos(
        mainboard=[c.name or c.input_name for c in mainboard],
        commanders=[c.name or c.input_name for c in commanders],
    )
    report = analyze_deck(
        commanders,
        mainboard,
        combos=combos,
        simulation_metrics=None,
        deck_name=sample.title,
    )
    return report.power_rating


def test_get_samples_returns_three_curated_decks(offline_client: TestClient) -> None:
    response = offline_client.get("/api/v1/samples")
    assert response.status_code == 200
    payload = response.json()
    samples = payload["samples"]

    assert [s["id"] for s in samples] == [
        "precon_simic",
        "jace_polymorph",
        "cedh_blue_farm",
    ]
    for sample in samples:
        assert sample["card_count"] == 100
        assert sample["decklist_text"].strip()
        assert sample["preview_image_uri"]
        assert len(sample["commanders"]) >= 1


def test_analyze_sample_decks_offline(offline_client: TestClient) -> None:
    # 1. Upgraded Precon (Bracket 2 baseline)
    precon_res = offline_client.post(
        "/api/v1/analyze",
        json={"sample_deck_id": "precon_simic"},
    )
    assert precon_res.status_code == 200
    precon = precon_res.json()
    assert precon["engine_version"] == offline_client.get("/health").json()["version"]
    assert precon["formula_version"] == "2.0.0"
    assert precon["combos_status"] == "ok"
    assert precon["source_type"] == "sample"
    assert precon["sample_deck_id"] == "precon_simic"
    assert precon["legality"]["is_legal"] is True
    assert precon["legality"]["total_cards"] == 100
    assert precon["unresolved_cards"] == []
    assert precon["simulation_warning"] is None
    assert precon["simulation"] is not None
    _assert_valid_simulation_payload(precon["simulation"])
    assert precon["analysis"]["used_simulation"] is False
    assert precon["analysis"]["power_rating"] == _compute_static_reference_power("precon_simic")
    assert precon["analysis"]["official_bracket"]["official_bracket"] == 2

    # 2. Jace, Multiverse Architect — Polymorph Cheat Lens + Anti-Synergy + DFC + Goldfish
    jace_res = offline_client.post(
        "/api/v1/analyze",
        json={"sample_deck_id": "jace_polymorph"},
    )
    assert jace_res.status_code == 200
    jace = jace_res.json()
    assert jace["legality"]["is_legal"] is True
    assert jace["legality"]["total_cards"] == 100
    assert jace["unresolved_cards"] == []
    assert jace["simulation_warning"] is None
    assert jace["simulation"] is not None
    _assert_valid_simulation_payload(jace["simulation"])
    assert jace["simulation"]["lens_payoff_rate"] > 0.0
    assert any(
        item["archetype"] == "polymorph" and item["commanders"]
        for item in jace["intelligence"]["strategies"]
    )
    assert jace["simulation"]["avg_lens_payoff_turn"] is not None
    assert jace["analysis"]["used_simulation"] is False
    assert jace["analysis"]["power_rating"] == _compute_static_reference_power("jace_polymorph")

    lenses = [lens["lens_type"] for lens in jace["analysis"]["active_lenses"]]
    assert "POLYMORPH_CHEAT_LENS" in lenses
    assert jace["analysis"]["effective_avg_cmc"] < jace["analysis"]["raw_avg_cmc"]

    anti_names = {item["name"] for item in jace["analysis"]["anti_synergies"]}
    assert "Ornithopter of Paradise" in anti_names
    assert "Silver Myr" in anti_names

    dfc_cards = [
        card
        for card in jace["mainboard"]
        if (card.get("name") or "")
        in {
            "Sink into Stupor // Soporific Springs",
            "Sea Gate Restoration // Sea Gate, Reborn",
        }
    ]
    assert len(dfc_cards) >= 1
    for dfc in dfc_cards:
        assert dfc["image_uris"]["normal"]
        assert len(dfc["card_faces"]) == 2
        assert dfc["card_faces"][0]["image_uris"]["normal"]
        assert dfc["card_faces"][1]["image_uris"]["normal"]

    # 3. Blue Farm cEDH (Bracket 5 + Fast Mana + 2-Card Combos + Partner Goldfish)
    cedh_res = offline_client.post(
        "/api/v1/analyze",
        json={"sample_deck_id": "cedh_blue_farm"},
    )
    assert cedh_res.status_code == 200
    cedh = cedh_res.json()
    assert cedh["legality"]["is_legal"] is True
    assert cedh["legality"]["total_cards"] == 100
    assert cedh["legality"]["commander_count"] == 2
    assert cedh["unresolved_cards"] == []
    assert cedh["simulation_warning"] is None
    assert cedh["simulation"] is not None
    _assert_valid_simulation_payload(cedh["simulation"])
    assert cedh["simulation"]["lens_payoff_rate"] is None
    assert cedh["simulation"]["commander_cast_rate"] > 0.0
    assert cedh["analysis"]["used_simulation"] is False
    assert cedh["analysis"]["power_rating"] == _compute_static_reference_power("cedh_blue_farm")
    assert cedh["analysis"]["official_bracket"]["official_bracket"] == 5
    assert cedh["analysis"]["official_bracket"]["permanent_fast_mana_count"] > 0
    assert len(cedh["combos"]["two_card_combos"]) >= 1


def test_analyze_plain_text_with_commander_override_and_draft_warnings(
    offline_client: TestClient,
) -> None:
    response = offline_client.post(
        "/api/v1/analyze",
        json={
            "decklist_text": (
                "1 Sol Ring\n"
                "1 Brainstorm\n"
                "1 Polymorph\n"
                "1 Hullbreaker Horror\n"
                "5 Island\n"
            ),
            "commander_overrides": ["Jace, Multiverse Architect"],
            "deck_name": "Jace Polymorph Draft",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["source_type"] == "text"
    assert payload["deck_name"] == "Jace Polymorph Draft"
    assert [c["name"] for c in payload["commanders"]] == ["Jace, Multiverse Architect"]
    assert payload["legality"]["is_legal"] is False
    assert any(err["code"] == "INVALID_DECK_SIZE" for err in payload["legality"]["errors"])
    assert payload["simulation"] is None
    assert payload["simulation_warning"] is not None
    assert "static analysis only" in payload["simulation_warning"].lower()
    lenses = [lens["lens_type"] for lens in payload["analysis"]["active_lenses"]]
    assert "POLYMORPH_CHEAT_LENS" in lenses


def test_analyze_unresolved_card_falls_back_to_static_only(
    offline_client: TestClient,
) -> None:
    response = offline_client.post(
        "/api/v1/analyze",
        json={
            "decklist_text": (
                "COMMANDER:\n"
                "1 Jace, Multiverse Architect\n\n"
                "Deck\n"
                "98 Island\n"
                "1 Nonexistent Phantom Card\n"
            ),
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["unresolved_cards"] == ["Nonexistent Phantom Card"]
    assert payload["simulation"] is None
    assert payload["simulation_warning"] is not None
    assert "unresolved card" in payload["simulation_warning"].lower()
    assert "static analysis only" in payload["simulation_warning"].lower()
    assert payload["analysis"]["power_rating"] > 0


def test_analyze_moxfield_403_returns_structured_fallback() -> None:
    def _mock_moxfield_403(request: httpx.Request) -> httpx.Response:  # noqa: ARG001
        return httpx.Response(status_code=403, json={"message": "Cloudflare challenge"})

    mock_http = httpx.Client(transport=httpx.MockTransport(_mock_moxfield_403))
    app.dependency_overrides[get_analyze_card_catalog] = lambda: get_sample_card_catalog()
    app.dependency_overrides[get_analyze_spellbook_client] = lambda: _StubSpellbookClient()
    app.dependency_overrides[get_analyze_http_client] = lambda: mock_http
    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/analyze",
            json={"url": "https://www.moxfield.com/decks/abc123XYZ"},
        )
        assert response.status_code == 502
        detail = response.json()["detail"]
        assert detail["code"] == "MOXFIELD_CLOUDFLARE_BLOCKED"
        assert detail["fallback_action"] == "paste_plain_text"
    finally:
        mock_http.close()
        app.dependency_overrides.clear()


def test_analyze_graceful_fallback_when_spellbook_fails() -> None:
    app.dependency_overrides[get_analyze_card_catalog] = lambda: get_sample_card_catalog()
    app.dependency_overrides[get_analyze_spellbook_client] = lambda: _FailingSpellbookClient()
    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/analyze",
            json={"sample_deck_id": "jace_polymorph"},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["combos_status"] == "unavailable"
        assert payload["combo_warning"] is not None
        assert "unavailable" in payload["combo_warning"].lower()
        assert payload["combos"]["total_exact_combos"] == 0
        assert payload["analysis"]["power_rating"] > 0
        assert payload["simulation"] is not None
        assert payload["simulation"]["iterations"] == 1000
        assert payload["simulation_warning"] is None
    finally:
        app.dependency_overrides.clear()


def test_analyze_response_time_for_sample_decks(offline_client: TestClient) -> None:
    for sample_id in ("precon_simic", "jace_polymorph", "cedh_blue_farm"):
        started = time.perf_counter()
        response = offline_client.post(
            "/api/v1/analyze",
            json={"sample_deck_id": sample_id},
        )
        elapsed_s = time.perf_counter() - started
        assert response.status_code == 200
        assert response.json()["simulation"]["iterations"] == 1000
        assert elapsed_s < 2.0, f"{sample_id} took {elapsed_s:.3f}s"


def test_analyze_invalid_sample_returns_404(offline_client: TestClient) -> None:
    response = offline_client.post(
        "/api/v1/analyze",
        json={"sample_deck_id": "does_not_exist"},
    )
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "SAMPLE_DECK_NOT_FOUND"


def test_analyze_empty_payload_returns_422(offline_client: TestClient) -> None:
    response = offline_client.post("/api/v1/analyze", json={})
    assert response.status_code == 422


def test_cors_allows_localhost_and_frontend_origin_env(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FRONTEND_ORIGIN", "https://mtgranking.vercel.app")
    configured_app = create_app()
    client = TestClient(configured_app)

    for origin in ("http://localhost:5173", "https://mtgranking.vercel.app"):
        resp = client.options(
            "/api/v1/analyze",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert resp.status_code == 200
        assert resp.headers.get("access-control-allow-origin") == origin

def test_cached_combo_status(offline_client: TestClient) -> None:
    class Cached(_StubSpellbookClient):
        def find_combos(self, **kwargs):
            return super().find_combos(**kwargs).model_copy(update={"cached": True})

    app.dependency_overrides[get_analyze_spellbook_client] = Cached
    payload = offline_client.post("/api/v1/analyze", json={"sample_deck_id": "precon_simic"}).json()
    assert payload["combos_status"] == "cached"
    assert payload["combos"]["cached"] is True


def test_event_unknown_and_unreached() -> None:
    from app.api.analyze import summarize_event
    from app.simulator.events import EventCurve

    assert summarize_event(None) is None
    curve = summarize_event(EventCurve((100, 0, 0)))
    assert curve.median_turn is None and curve.waiting_turns == 2
    assert curve.checkpoints[-1].ci_low == 0
    assert curve.checkpoints[-1].ci_high == pytest.approx(0.0369935, abs=1e-6)
