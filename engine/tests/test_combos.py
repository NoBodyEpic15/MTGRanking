"""Unit and PostgreSQL cache integration tests for Commander Spellbook client."""

from __future__ import annotations

import os
from typing import Any

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient

from app.api.combos import get_spellbook_client
from app.combos.spellbook import (
    CommanderSpellbookClient,
    SpellbookLookupError,
    compute_deck_hash,
)
from app.main import app
from database.migrate import apply_migrations


def _sample_spellbook_payload() -> dict[str, Any]:
    return {
        "results": {
            "identity": "WUB",
            "included": [
                {
                    "id": "742-1295",
                    "identity": "UB",
                    "manaNeeded": "{U}{U}{B}",
                    "easyPrerequisites": "Both cards in hand.",
                    "notablePrerequisites": "",
                    "description": "Cast Demonic Consultation, then Thassa's Oracle.",
                    "bracketTag": "R",
                    "popularity": 150000,
                    "salt": 3.47,
                    "uses": [
                        {
                            "card": {
                                "name": "Demonic Consultation",
                                "oracleId": "9a1412db-45ad-46ea-8f12-a85d203113d8",
                                "imageUriFrontNormal": "https://cards.scryfall.io/normal/dc.jpg",
                            },
                            "quantity": 1,
                            "mustBeCommander": False,
                        },
                        {
                            "card": {
                                "name": "Thassa's Oracle",
                                "oracleId": "1de1b591-a73f-4974-b507-8c63e07a0868",
                                "imageUriFrontNormal": "https://cards.scryfall.io/normal/thor.jpg",
                            },
                            "quantity": 1,
                            "mustBeCommander": False,
                        },
                    ],
                    "requires": [],
                    "produces": [{"feature": {"name": "Win the game"}}],
                },
                {
                    "id": "cmd-3-card",
                    "identity": "WUB",
                    "manaNeeded": "{2}{W}{U}{B}",
                    "description": "Three card commander loop.",
                    "bracketTag": "S",
                    "popularity": 8500,
                    "uses": [
                        {"card": {"name": "Tymna the Weaver"}, "quantity": 1},
                        {"card": {"name": "Isochron Scepter"}, "quantity": 1},
                        {"card": {"name": "Dramatic Reversal"}, "quantity": 1},
                    ],
                    "requires": [],
                    "produces": [{"feature": {"name": "Infinite mana"}}],
                },
                {
                    "id": "4-card-loop",
                    "identity": "WUB",
                    "manaNeeded": "{5}",
                    "description": "Four piece value loop.",
                    "popularity": 1200,
                    "uses": [
                        {"card": {"name": "Isochron Scepter"}, "quantity": 1},
                        {"card": {"name": "Dramatic Reversal"}, "quantity": 1},
                        {"card": {"name": "Sol Ring"}, "quantity": 1},
                        {"card": {"name": "Sensei's Divining Top"}, "quantity": 1},
                    ],
                    "requires": [],
                    "produces": [{"feature": {"name": "Infinite draw"}}],
                },
            ],
            "almostIncluded": [
                {
                    "id": "1295-3093",
                    "identity": "UB",
                    "manaNeeded": "{1}{U}{U}{B}",
                    "description": "Cast Tainted Pact + Thassa's Oracle.",
                    "popularity": 95000,
                    "uses": [
                        {"card": {"name": "Thassa's Oracle"}, "quantity": 1},
                        {"card": {"name": "Tainted Pact"}, "quantity": 1},
                    ],
                    "requires": [],
                    "produces": [{"feature": {"name": "Win the game"}}],
                },
                {
                    "id": "two-missing-filtered",
                    "identity": "UB",
                    "manaNeeded": "{4}",
                    "description": "Missing two pieces; excluded from 1-away near combos.",
                    "popularity": 50000,
                    "uses": [
                        {"card": {"name": "Sol Ring"}, "quantity": 1},
                        {"card": {"name": "Missing Piece A"}, "quantity": 1},
                        {"card": {"name": "Missing Piece B"}, "quantity": 1},
                    ],
                    "requires": [],
                    "produces": [{"feature": {"name": "Infinite mana"}}],
                },
            ],
        }
    }


def test_compute_deck_hash_is_deterministic() -> None:
    h1 = compute_deck_hash(
        mainboard=["Sol Ring", "  Thassa's Oracle ", "Demonic Consultation"],
        commanders=["Tymna the Weaver"],
    )
    h2 = compute_deck_hash(
        mainboard=["demonic consultation", "Thassa’s Oracle", "sol ring"],
        commanders=["tymna the weaver"],
    )
    h3 = compute_deck_hash(
        mainboard=["Sol Ring", "Thassa's Oracle", "Demonic Consultation", "Tymna the Weaver"],
        commanders=[],
    )
    assert h1 == h2
    assert h1 != h3


def test_spellbook_client_grouping_commander_flag_and_near_combos() -> None:
    payload = _sample_spellbook_payload()
    captured_requests: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_requests.append(request.read())  # type: ignore[arg-type]
        return httpx.Response(200, json=payload)

    with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
        client = CommanderSpellbookClient(
            api_url="https://backend.commanderspellbook.com/find-my-combos",
            database_url="",
            http_client=http_client,
        )
        res = client.find_combos(
            mainboard=[
                "Thassa's Oracle",
                "Demonic Consultation",
                "Isochron Scepter",
                "Dramatic Reversal",
                "Sol Ring",
                "Sensei's Divining Top",
            ],
            commanders=["Tymna the Weaver"],
        )

    assert len(captured_requests) == 1
    assert res.cached is False
    assert res.total_exact_combos == 3
    assert res.commander_combo_count == 1
    assert len(res.two_card_combos) == 1
    assert res.two_card_combos[0].id == "742-1295"
    assert res.two_card_combos[0].uses_commander is False
    assert len(res.three_card_combos) == 1
    assert res.three_card_combos[0].uses_commander is True
    assert len(res.four_plus_card_combos) == 1
    assert res.total_near_combos == 1
    assert len(res.near_combos) == 1
    assert res.near_combos[0].missing_cards == ["Tainted Pact"]


def test_combos_api_endpoint_and_error_handling() -> None:
    payload = _sample_spellbook_payload()

    def ok_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    def fail_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="Upstream down")

    ok_http = httpx.Client(transport=httpx.MockTransport(ok_handler))
    ok_client = CommanderSpellbookClient(database_url="", http_client=ok_http)
    app.dependency_overrides[get_spellbook_client] = lambda: ok_client
    try:
        test_client = TestClient(app)
        resp = test_client.post(
            "/api/v1/combos",
            json={
                "commanders": ["Tymna the Weaver"],
                "mainboard": ["Thassa's Oracle", "Demonic Consultation"],
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["total_exact_combos"] == 3
        assert body["two_card_combos"][0]["produces"] == ["Win the game"]
    finally:
        app.dependency_overrides.clear()
        ok_http.close()

    fail_http = httpx.Client(transport=httpx.MockTransport(fail_handler))
    fail_client = CommanderSpellbookClient(database_url="", http_client=fail_http)
    app.dependency_overrides[get_spellbook_client] = lambda: fail_client
    try:
        test_client = TestClient(app)
        resp_err = test_client.post(
            "/api/v1/combos",
            json={"commanders": ["Tymna the Weaver"], "mainboard": ["Sol Ring"]},
        )
        assert resp_err.status_code == 502
        assert resp_err.json()["detail"]["code"] == "SPELLBOOK_LOOKUP_FAILED"
    finally:
        app.dependency_overrides.clear()
        fail_http.close()


def test_spellbook_postgres_cache_hit_bypass_and_expiry() -> None:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        pytest.skip("DATABASE_URL not set; skipping PostgreSQL combo_cache integration test.")

    apply_migrations(database_url)
    with psycopg.connect(database_url) as conn:
        with conn.transaction():
            conn.execute("TRUNCATE combo_cache;")

    call_count = 0
    payload = _sample_spellbook_payload()

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(200, json=payload)

    mainboard = [
        "Thassa's Oracle",
        "Demonic Consultation",
        "Isochron Scepter",
        "Dramatic Reversal",
        "Sol Ring",
        "Sensei's Divining Top",
    ]
    commanders = ["Tymna the Weaver"]

    with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
        client = CommanderSpellbookClient(
            database_url=database_url,
            ttl_hours=24,
            http_client=http_client,
        )

        # 1. Cache miss -> queries API and persists into combo_cache
        res1 = client.find_combos(mainboard=mainboard, commanders=commanders)
        assert res1.cached is False
        assert call_count == 1

        # 2. Repeat call -> served from combo_cache without HTTP call
        res2 = client.find_combos(mainboard=list(reversed(mainboard)), commanders=commanders)
        assert res2.cached is True
        assert call_count == 1
        assert res2.deck_hash == res1.deck_hash

        # 3. bypass_cache=True -> forces fresh API call
        res3 = client.find_combos(mainboard=mainboard, commanders=commanders, bypass_cache=True)
        assert res3.cached is False
        assert call_count == 2

        # 4. Expired cache row -> triggers fresh API call
        with psycopg.connect(database_url) as conn:
            with conn.transaction():
                conn.execute(
                    "UPDATE combo_cache SET expires_at = NOW() - INTERVAL '1 minute' "
                    "WHERE deck_hash = %s;",
                    (res1.deck_hash,),
                )
        res4 = client.find_combos(mainboard=mainboard, commanders=commanders)
        assert res4.cached is False
        assert call_count == 3


def test_spellbook_client_raises_on_network_error() -> None:
    def err_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused", request=request)

    with httpx.Client(transport=httpx.MockTransport(err_handler)) as http_client:
        client = CommanderSpellbookClient(database_url="", http_client=http_client)
        with pytest.raises(SpellbookLookupError):
            client.find_combos(mainboard=["Sol Ring"], commanders=["Tymna the Weaver"])
