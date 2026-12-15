"""Unit and PostgreSQL integration tests for deck importers, resolver, and legality validator."""

from __future__ import annotations

import json
import os
from typing import Any

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient

from app.api.importers import get_card_catalog, get_import_http_client
from app.card_intel.scryfall_parser import normalize_card_name, normalize_scryfall_card
from app.importers.archidekt import extract_archidekt_deck_id, fetch_archidekt_deck
from app.importers.models import (
    CardRecord,
    DeckImportError,
    MoxfieldBlockedError,
    ParsedDeck,
    RawDeckEntry,
    ResolvedDeckCard,
)
from app.importers.moxfield import extract_moxfield_deck_id, fetch_moxfield_deck
from app.importers.resolver import (
    CardResolver,
    InMemoryCardCatalog,
    PostgresCardCatalog,
    trigram_similarity,
)
from app.importers.text_parser import parse_decklist_text
from app.importers.validator import validate_commander_deck
from app.main import app
from database.migrate import apply_migrations


def _make_card(
    *,
    oracle_id: str,
    name: str,
    type_line: str = "Artifact",
    oracle_text: str = "",
    color_identity: list[str] | None = None,
    colors: list[str] | None = None,
    keywords: list[str] | None = None,
    commander_legality: str = "legal",
    front_face_name: str | None = None,
    layout: str = "normal",
    card_faces: list[dict[str, Any]] | None = None,
    edhrec_rank: int | None = 100,
) -> CardRecord:
    return CardRecord(
        oracle_id=oracle_id,
        name=name,
        name_normalized=normalize_card_name(name),
        front_face_name=front_face_name,
        layout=layout,
        mana_cost="{1}",
        cmc=1.0,
        type_line=type_line,
        oracle_text=oracle_text,
        colors=list(colors or []),
        color_identity=list(color_identity or []),
        keywords=list(keywords or []),
        legalities={"commander": commander_legality},
        edhrec_rank=edhrec_rank,
        prices={"usd": "1.00"},
        image_uris={"normal": f"https://cards.scryfall.io/normal/{oracle_id}.jpg"},
        card_faces=list(card_faces or []),
        oracle_tags=[],
    )


def _sample_catalog() -> InMemoryCardCatalog:
    cards: list[CardRecord] = [
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000001",
            name="Jace, Multiverse Architect",
            type_line="Legendary Planeswalker — Jace",
            oracle_text="Jace, Multiverse Architect can be your commander.",
            color_identity=["U"],
            colors=["U"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000002",
            name="Tymna the Weaver",
            type_line="Legendary Creature — Human Cleric",
            oracle_text="Lifelink\nPartner",
            color_identity=["W", "B"],
            colors=["W", "B"],
            keywords=["Lifelink", "Partner"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000003",
            name="Kraum, Ludevic's Opus",
            type_line="Legendary Creature — Zombie Horror",
            oracle_text="Flying, haste\nPartner",
            color_identity=["U", "R"],
            colors=["U", "R"],
            keywords=["Flying", "Haste", "Partner"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000004",
            name="Pir, Imaginative Rascal",
            type_line="Legendary Creature — Human",
            oracle_text="Partner with Toothy, Imaginary Friend (When this creature enters...)",
            color_identity=["G"],
            colors=["G"],
            keywords=["Partner with"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000005",
            name="Toothy, Imaginary Friend",
            type_line="Legendary Creature — Illusion",
            oracle_text="Partner with Pir, Imaginative Rascal",
            color_identity=["U"],
            colors=["U"],
            keywords=["Partner with"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000006",
            name="Wilson, Refined Grizzly",
            type_line="Legendary Creature — Bear Warrior",
            oracle_text="Vigilance, reach, trample\nChoose a Background",
            color_identity=["G"],
            colors=["G"],
            keywords=["Choose a Background"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000007",
            name="Cultist of the Absolute",
            type_line="Legendary Enchantment — Background",
            oracle_text="Commander creatures you own get +3/+3.",
            color_identity=["B"],
            colors=["B"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000008",
            name="The Tenth Doctor",
            type_line="Legendary Creature — Time Lord Doctor",
            oracle_text="Whenever you attack...",
            color_identity=["U", "R"],
            colors=["U", "R"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000009",
            name="Rose Tyler",
            type_line="Legendary Creature — Human",
            oracle_text="Doctor's companion",
            color_identity=["W"],
            colors=["W"],
            keywords=["Doctor's companion"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000010",
            name="Sol Ring",
            type_line="Artifact",
            oracle_text="{T}: Add {C}{C}.",
            edhrec_rank=1,
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000011",
            name="Arcane Signet",
            type_line="Artifact",
            oracle_text="{T}: Add one mana of any color in your commander's color identity.",
            edhrec_rank=2,
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000012",
            name="Delver of Secrets // Insectile Aberration",
            front_face_name="Delver of Secrets",
            layout="transform",
            type_line="Creature — Human Wizard // Creature — Human Insect",
            color_identity=["U"],
            colors=["U"],
            card_faces=[
                {"name": "Delver of Secrets", "type_line": "Creature — Human Wizard"},
                {"name": "Insectile Aberration", "type_line": "Creature — Human Insect"},
            ],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000013",
            name="Island",
            type_line="Basic Land — Island",
            oracle_text="({T}: Add {U}.)",
            color_identity=["U"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000014",
            name="Swamp",
            type_line="Basic Land — Swamp",
            oracle_text="({T}: Add {B}.)",
            color_identity=["B"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000015",
            name="Relentless Rats",
            type_line="Creature — Rat",
            oracle_text="A deck can have any number of cards named Relentless Rats.",
            color_identity=["B"],
            colors=["B"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000016",
            name="Nazgûl",
            type_line="Creature — Wraith Knight",
            oracle_text="Deathtouch\nA deck can have up to nine cards named Nazgûl.",
            color_identity=["B"],
            colors=["B"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000017",
            name="Seven Dwarves",
            type_line="Creature — Dwarf",
            oracle_text="A deck can have up to seven cards named Seven Dwarves.",
            color_identity=["R"],
            colors=["R"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000018",
            name="Cultivate",
            type_line="Sorcery",
            oracle_text="Search your library for up to two basic land cards...",
            color_identity=["G"],
            colors=["G"],
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000019",
            name="Mana Crypt",
            type_line="Artifact",
            oracle_text="{T}: Add {C}{C}.",
            commander_legality="banned",
        ),
        _make_card(
            oracle_id="00000000-0000-4000-8000-000000000020",
            name="Fire // Ice",
            front_face_name="Fire",
            layout="split",
            type_line="Instant // Instant",
            color_identity=["U", "R"],
            colors=["U", "R"],
        ),
    ]
    # Add 70 filler colorless artifacts for valid 100-card deck tests.
    for idx in range(1, 71):
        cards.append(
            _make_card(
                oracle_id=f"10000000-0000-4000-8000-{idx:012d}",
                name=f"Relic #{idx}",
                type_line="Artifact",
                edhrec_rank=500 + idx,
            )
        )
    return InMemoryCardCatalog(cards)


def _resolve_card(
    catalog: InMemoryCardCatalog, name: str, *, section: str = "mainboard", quantity: int = 1
) -> ResolvedDeckCard:
    resolver = CardResolver(catalog)
    resolved, _ = resolver.resolve_entry(
        RawDeckEntry(name=name, quantity=quantity, section=section),  # type: ignore[arg-type]
        section=section,  # type: ignore[arg-type]
    )
    return resolved


def test_parse_decklist_text_formats_and_headers() -> None:
    text = """
    // MTGO & Moxfield mix
    COMMANDER:
    1 Jace, Multiverse Architect (FRC) 1 *F*

    Deck
    1 Sol Ring
    1x Arcane Signet (CMM) 123 *F*
    1x Delver of Secrets / Insectile Aberration (ISD) 51 [Creatures] ^Have,#37d67a^
    1 Fire // Ice #draw
    1 Sol Ring

    Sideboard:
    1x Pact of Negation (TSR) 77

    Maybeboard (1)
    1 Mana Drain [Maybeboard{noDeck}]
    """
    parsed = parse_decklist_text(text)
    assert [c.name for c in parsed.commanders] == ["Jace, Multiverse Architect"]
    main_map = {c.name: c.quantity for c in parsed.mainboard}
    assert main_map["Sol Ring"] == 2
    assert main_map["Arcane Signet"] == 1
    assert main_map["Delver of Secrets // Insectile Aberration"] == 1
    assert main_map["Fire // Ice"] == 1
    assert len(parsed.ignored_cards) == 2
    assert any(w.code == "IGNORED_NON_DECK_CARDS" for w in parsed.parse_warnings)


def test_parse_decklist_text_inline_cmdr_and_archidekt_tags() -> None:
    text = """
    1 Tymna the Weaver *CMDR*
    1 Kraum, Ludevic's Opus [Commander{top}]
    1 Sol Ring [Ramp] ^Have,#37d67a^
    1 Mana Crypt [Maybeboard{noDeck}]
    """
    parsed = parse_decklist_text(text)
    assert [c.name for c in parsed.commanders] == ["Tymna the Weaver", "Kraum, Ludevic's Opus"]
    assert [c.name for c in parsed.mainboard] == ["Sol Ring"]
    assert [c.name for c in parsed.ignored_cards] == ["Mana Crypt"]


def test_card_resolver_exact_front_face_trigram_and_unresolved() -> None:
    catalog = _sample_catalog()
    resolver = CardResolver(catalog)

    # Front-face DFC match
    delver, warns = resolver.resolve_entry(
        RawDeckEntry(name="Delver of Secrets"), section="mainboard"
    )
    assert delver.resolved is True
    assert delver.match_method == "front_face"
    assert delver.name == "Delver of Secrets // Insectile Aberration"
    assert warns == []

    # Trigram typo fallback
    assert trigram_similarity("Sol Rng", "Sol Ring") >= 0.45
    typo_card, typo_warns = resolver.resolve_entry(
        RawDeckEntry(name="Sol Rng"), section="mainboard"
    )
    assert typo_card.resolved is True
    assert typo_card.match_method == "trigram"
    assert typo_card.name == "Sol Ring"
    assert any(w.code == "FUZZY_MATCH" for w in typo_warns)

    # Unresolved card
    missing, missing_warns = resolver.resolve_entry(
        RawDeckEntry(name="Totally Nonexistent Card"), section="mainboard"
    )
    assert missing.resolved is False
    assert missing.match_method == "unresolved"
    assert any(w.code == "CARD_NOT_FOUND" for w in missing_warns)


def test_archidekt_importer_mocked() -> None:
    payload = {
        "id": 10282219,
        "name": "Jace Polymorph",
        "categories": [
            {"name": "Commander", "includedInDeck": True, "isPremier": True},
            {"name": "Sideboard", "includedInDeck": False, "isPremier": False},
            {"name": "Custom Cut Pool", "includedInDeck": False, "isPremier": False},
        ],
        "cards": [
            {
                "quantity": 1,
                "categories": ["Commander"],
                "card": {
                    "oracleCard": {
                        "name": "Jace, Multiverse Architect",
                        "uid": "00000000-0000-4000-8000-000000000001",
                    }
                },
            },
            {
                "quantity": 1,
                "categories": ["Ramp"],
                "card": {"oracleCard": {"name": "Sol Ring"}},
            },
            {
                "quantity": 1,
                "categories": ["Maybeboard"],
                "card": {"oracleCard": {"name": "Mana Crypt"}},
            },
            {
                "quantity": 1,
                "categories": ["Custom Cut Pool"],
                "card": {"oracleCard": {"name": "Cultivate"}},
            },
        ],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://archidekt.com/api/decks/10282219/":
            return httpx.Response(200, json=payload)
        return httpx.Response(404, json={"detail": "Not found"})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        parsed = fetch_archidekt_deck(
            "https://archidekt.com/decks/10282219/jace_polymorph",
            http_client=client,
        )
        assert parsed.source_type == "archidekt"
        assert parsed.deck_name == "Jace Polymorph"
        assert [c.name for c in parsed.commanders] == ["Jace, Multiverse Architect"]
        assert [c.name for c in parsed.mainboard] == ["Sol Ring"]
        assert {c.name for c in parsed.ignored_cards} == {"Mana Crypt", "Cultivate"}

        with pytest.raises(DeckImportError) as exc_info:
            fetch_archidekt_deck("https://archidekt.com/decks/999999/", http_client=client)
        assert exc_info.value.code == "DECK_NOT_FOUND"
        assert exc_info.value.status_code == 404

    assert extract_archidekt_deck_id("https://archidekt.com/decks/10282219/foo") == "10282219"


def test_moxfield_importer_user_agent_and_403_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MOXFIELD_USER_AGENT", "TestAgent/9.9")
    from app.config import get_settings

    get_settings.cache_clear()

    seen_headers: dict[str, str] = {}
    v3_payload = {
        "name": "Tymna Kraum Turbo",
        "boards": {
            "commanders": {
                "cards": {
                    "c1": {
                        "quantity": 1,
                        "card": {
                            "name": "Tymna the Weaver",
                            "oracle_id": "00000000-0000-4000-8000-000000000002",
                        },
                    },
                    "c2": {
                        "quantity": 1,
                        "card": {"name": "Kraum, Ludevic's Opus"},
                    },
                }
            },
            "mainboard": {
                "cards": {
                    "m1": {"quantity": 1, "card": {"name": "Sol Ring"}},
                    "m2": {"quantity": 2, "card": {"name": "Island"}},
                }
            },
            "sideboard": {"cards": {"s1": {"quantity": 1, "card": {"name": "Cultivate"}}}},
            "maybeboard": {"cards": {}},
        },
    }

    def handler(request: httpx.Request) -> httpx.Response:
        seen_headers["user-agent"] = request.headers.get("user-agent", "")
        if request.url.path.endswith("/goodDeck123"):
            return httpx.Response(200, json=v3_payload)
        if request.url.path.endswith("/blocked403"):
            return httpx.Response(403, text="<html>Just a moment...</html>")
        return httpx.Response(404, json={"message": "Not Found"})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        parsed = fetch_moxfield_deck(
            "https://www.moxfield.com/decks/goodDeck123", http_client=client
        )
        assert seen_headers["user-agent"] == "TestAgent/9.9"
        assert parsed.deck_name == "Tymna Kraum Turbo"
        assert {c.name for c in parsed.commanders} == {
            "Tymna the Weaver",
            "Kraum, Ludevic's Opus",
        }
        assert {c.name: c.quantity for c in parsed.mainboard} == {"Sol Ring": 1, "Island": 2}
        assert [c.name for c in parsed.ignored_cards] == ["Cultivate"]

        with pytest.raises(MoxfieldBlockedError) as blocked_exc:
            fetch_moxfield_deck("https://moxfield.com/decks/blocked403", http_client=client)
        assert blocked_exc.value.code == "MOXFIELD_CLOUDFLARE_BLOCKED"
        assert blocked_exc.value.fallback_action == "paste_plain_text"

        with pytest.raises(DeckImportError) as not_found_exc:
            fetch_moxfield_deck("https://moxfield.com/decks/missing999", http_client=client)
        assert not_found_exc.value.code == "DECK_NOT_FOUND"

    get_settings.cache_clear()
    assert extract_moxfield_deck_id("https://moxfield.com/decks/AbCd_12-x") == "AbCd_12-x"


def test_validator_legal_100_and_partner_variants() -> None:
    catalog = _sample_catalog()

    # Legal 100-card mono-U deck: 1 Jace + 30 Island + 69 distinct artifacts
    cmd = _resolve_card(catalog, "Jace, Multiverse Architect", section="commander")
    main = [_resolve_card(catalog, "Island", quantity=30)]
    for i in range(1, 70):
        main.append(_resolve_card(catalog, f"Relic #{i}"))
    report = validate_commander_deck([cmd], main)
    assert report.is_legal is True
    assert report.total_cards == 100
    assert report.color_identity == ["U"]

    # Legal Partner pair: 2 commanders + 98 mainboard
    tymna = _resolve_card(catalog, "Tymna the Weaver", section="commander")
    kraum = _resolve_card(catalog, "Kraum, Ludevic's Opus", section="commander")
    main_98 = [_resolve_card(catalog, "Island", quantity=28)]
    main_98.extend(_resolve_card(catalog, f"Relic #{i}") for i in range(1, 71))
    partner_report = validate_commander_deck([tymna, kraum], main_98)
    assert partner_report.is_legal is True
    assert partner_report.color_identity == ["W", "U", "B", "R"]

    # Mutual "Partner with", Background, and Doctor's Companion
    pir = _resolve_card(catalog, "Pir, Imaginative Rascal", section="commander")
    toothy = _resolve_card(catalog, "Toothy, Imaginary Friend", section="commander")
    assert validate_commander_deck([pir, toothy], main_98).is_legal is True

    wilson = _resolve_card(catalog, "Wilson, Refined Grizzly", section="commander")
    cultist = _resolve_card(catalog, "Cultist of the Absolute", section="commander")
    main_98_bg = [_resolve_card(catalog, "Swamp", quantity=28)]
    main_98_bg.extend(_resolve_card(catalog, f"Relic #{i}") for i in range(1, 71))
    assert validate_commander_deck([wilson, cultist], main_98_bg).is_legal is True

    tenth = _resolve_card(catalog, "The Tenth Doctor", section="commander")
    rose = _resolve_card(catalog, "Rose Tyler", section="commander")
    assert validate_commander_deck([tenth, rose], main_98).is_legal is True

    # Invalid pairing: Partner with + generic Partner
    invalid_pair = validate_commander_deck([pir, kraum], main_98)
    assert invalid_pair.is_legal is False
    assert any(e.code == "INVALID_PARTNER_PAIRING" for e in invalid_pair.errors)


def test_validator_singleton_exceptions_color_identity_banlist_and_draft() -> None:
    catalog = _sample_catalog()
    tymna = _resolve_card(catalog, "Tymna the Weaver", section="commander")

    # Relentless Rats (any number) + Nazgûl (9 legal) + Seven Dwarves (7? needs R, check copy limit)
    swamps_75 = _resolve_card(catalog, "Swamp", quantity=75)
    rats_15 = _resolve_card(catalog, "Relentless Rats", quantity=15)
    nazgul_9 = _resolve_card(catalog, "Nazgûl", quantity=9)
    report_ok = validate_commander_deck([tymna], [swamps_75, rats_15, nazgul_9])
    assert report_ok.is_legal is True

    # 10 Nazgûl violates copy limit
    nazgul_10 = _resolve_card(catalog, "Nazgûl", quantity=10)
    report_nazgul_bad = validate_commander_deck(
        [tymna], [_resolve_card(catalog, "Swamp", quantity=89), nazgul_10]
    )
    assert any(e.code == "COPY_LIMIT_EXCEEDED" for e in report_nazgul_bad.errors)

    # 8 Seven Dwarves violates copy limit
    kraum = _resolve_card(catalog, "Kraum, Ludevic's Opus", section="commander")
    dwarves_8 = _resolve_card(catalog, "Seven Dwarves", quantity=8)
    report_dwarves_bad = validate_commander_deck(
        [kraum], [_resolve_card(catalog, "Island", quantity=91), dwarves_8]
    )
    assert any(e.code == "COPY_LIMIT_EXCEEDED" for e in report_dwarves_bad.errors)

    # Singleton violation, color identity violation, banned card, and incomplete draft
    jace = _resolve_card(catalog, "Jace, Multiverse Architect", section="commander")
    draft_cards = [
        _resolve_card(catalog, "Sol Ring", quantity=2),
        _resolve_card(catalog, "Cultivate", quantity=1),
        _resolve_card(catalog, "Mana Crypt", quantity=1),
    ]
    draft_report = validate_commander_deck([jace], draft_cards)
    codes = {e.code for e in draft_report.errors}
    assert {
        "INVALID_DECK_SIZE",
        "SINGLETON_VIOLATION",
        "COLOR_IDENTITY_VIOLATION",
        "BANNED_CARD",
    }.issubset(codes)


def test_import_api_endpoints_and_moxfield_403_response() -> None:
    catalog = _sample_catalog()

    def mock_handler(request: httpx.Request) -> httpx.Response:
        if "archidekt.com" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "name": "API Archidekt",
                    "cards": [
                        {
                            "quantity": 1,
                            "categories": ["Commander"],
                            "card": {"oracleCard": {"name": "Jace, Multiverse Architect"}},
                        },
                        {
                            "quantity": 1,
                            "categories": ["Ramp"],
                            "card": {"oracleCard": {"name": "Sol Ring"}},
                        },
                    ],
                },
            )
        if "api2.moxfield.com" in str(request.url):
            return httpx.Response(403, text="Cloudflare Access Denied")
        return httpx.Response(404)

    mock_client = httpx.Client(transport=httpx.MockTransport(mock_handler))
    app.dependency_overrides[get_card_catalog] = lambda: catalog
    app.dependency_overrides[get_import_http_client] = lambda: mock_client
    try:
        client = TestClient(app)

        # Plain-text import with commander_overrides
        res_text = client.post(
            "/api/v1/import",
            json={
                "input": "1 Jace, Multiverse Architect\n1 Sol Ring\n1 Delver of Secrets\n",
                "commander_overrides": ["Jace, Multiverse Architect"],
            },
        )
        assert res_text.status_code == 200
        body = res_text.json()
        assert body["source_type"] == "text"
        assert [c["name"] for c in body["commanders"]] == ["Jace, Multiverse Architect"]
        assert len(body["mainboard"]) == 2
        assert body["legality"]["total_cards"] == 3
        assert body["legality"]["is_legal"] is False

        # Archidekt URL auto-detection
        res_arch = client.post(
            "/api/v1/import",
            json={"input": "https://archidekt.com/decks/10282219/test"},
        )
        assert res_arch.status_code == 200
        assert res_arch.json()["source_type"] == "archidekt"
        assert res_arch.json()["deck_name"] == "API Archidekt"

        # Moxfield 403 returns structured paste_plain_text fallback
        res_mox = client.post(
            "/api/v1/import",
            json={"input": "https://www.moxfield.com/decks/blocked123"},
        )
        assert res_mox.status_code == 502
        detail = res_mox.json()["detail"]
        assert detail["code"] == "MOXFIELD_CLOUDFLARE_BLOCKED"
        assert detail["fallback_action"] == "paste_plain_text"
    finally:
        app.dependency_overrides.clear()
        mock_client.close()


def test_postgres_card_catalog_exact_dfc_and_trigram() -> None:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        pytest.skip("DATABASE_URL not set; skipping PostgreSQL card catalog integration test.")

    apply_migrations(database_url)

    sample_raw = [
        {
            "oracle_id": "6ad8011d-3471-4369-9d68-b264cc027487",
            "name": "Sol Ring",
            "layout": "normal",
            "mana_cost": "{1}",
            "cmc": 1.0,
            "type_line": "Artifact",
            "oracle_text": "{T}: Add {C}{C}.",
            "colors": [],
            "color_identity": [],
            "keywords": [],
            "legalities": {"commander": "legal"},
            "edhrec_rank": 1,
            "prices": {"usd": "1.25"},
            "image_uris": {"normal": "https://cards.scryfall.io/normal/sol-ring.jpg"},
        },
        {
            "oracle_id": "edd531b9-f615-4399-8c8c-1c5e18c4acbf",
            "name": "Delver of Secrets // Insectile Aberration",
            "layout": "transform",
            "cmc": 1.0,
            "type_line": "Creature — Human Wizard // Creature — Human Insect",
            "color_identity": ["U"],
            "keywords": ["Flying", "Transform"],
            "legalities": {"commander": "legal"},
            "edhrec_rank": 2400,
            "card_faces": [
                {
                    "name": "Delver of Secrets",
                    "mana_cost": "{U}",
                    "type_line": "Creature — Human Wizard",
                    "oracle_text": "At the beginning of your upkeep...",
                    "colors": ["U"],
                    "image_uris": {"normal": "https://cards.scryfall.io/normal/delver-front.jpg"},
                },
                {
                    "name": "Insectile Aberration",
                    "mana_cost": "",
                    "type_line": "Creature — Human Insect",
                    "oracle_text": "Flying",
                    "colors": ["U"],
                    "image_uris": {"normal": "https://cards.scryfall.io/normal/delver-back.jpg"},
                },
            ],
        },
    ]

    with psycopg.connect(database_url) as conn:
        with conn.transaction():
            conn.execute("TRUNCATE cards;")
            for raw in sample_raw:
                card = normalize_scryfall_card(raw)
                assert card is not None
                conn.execute(
                    """
                    INSERT INTO cards (
                        oracle_id, name, name_normalized, front_face_name, layout,
                        mana_cost, cmc, type_line, oracle_text, colors, color_identity,
                        keywords, legalities, edhrec_rank, prices, image_uris, card_faces,
                        oracle_tags
                    )
                    VALUES (
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s, %s
                    )
                    """,
                    (
                        card["oracle_id"],
                        card["name"],
                        card["name_normalized"],
                        card["front_face_name"],
                        card["layout"],
                        card["mana_cost"],
                        card["cmc"],
                        card["type_line"],
                        card["oracle_text"],
                        card["colors"],
                        card["color_identity"],
                        card["keywords"],
                        json.dumps(card["legalities"]),
                        card["edhrec_rank"],
                        json.dumps(card["prices"]),
                        json.dumps(card["image_uris"]),
                        json.dumps(card["card_faces"]),
                        card["oracle_tags"],
                    ),
                )

    with PostgresCardCatalog(database_url) as catalog:
        resolver = CardResolver(catalog)

        sol, _ = resolver.resolve_entry(RawDeckEntry(name="Sol Ring"), section="mainboard")
        assert sol.resolved is True
        assert sol.match_method == "exact_name"

        delver, _ = resolver.resolve_entry(
            RawDeckEntry(name="Delver of Secrets"), section="mainboard"
        )
        assert delver.resolved is True
        assert delver.match_method == "front_face"
        assert delver.name == "Delver of Secrets // Insectile Aberration"

        typo, typo_warns = resolver.resolve_entry(
            RawDeckEntry(name="Sol Rng"), section="mainboard"
        )
        assert typo.resolved is True
        assert typo.match_method == "trigram"
        assert typo.name == "Sol Ring"
        assert any(w.code == "FUZZY_MATCH" for w in typo_warns)

        deck = ParsedDeck(
            source_type="text",
            mainboard=[
                RawDeckEntry(name="Sol Ring"),
                RawDeckEntry(name="Delver of Secrets"),
                RawDeckEntry(name="Sol Rng"),
            ],
        )
        prepared = catalog.for_deck(deck.mainboard)
        for entry in deck.mainboard:
            assert CardResolver(prepared).resolve_entry(
                entry, section="mainboard"
            ) == resolver.resolve_entry(entry, section="mainboard")
        hinted = RawDeckEntry(name="Other", oracle_id_hint=sol.oracle_id.upper())
        assert CardResolver(catalog.for_deck([hinted])).resolve_entry(
            hinted, section="mainboard"
        ) == resolver.resolve_entry(hinted, section="mainboard")


def test_exact_deck_resolution_batches_once_per_request(monkeypatch):
    from unittest.mock import MagicMock
    from uuid import UUID

    from app.api.analyze import CompositeCardCatalog

    db = PostgresCardCatalog("test")
    cursor = MagicMock()
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cursor
    monkeypatch.setattr(db, "_get_conn", lambda: conn)
    rows = [
        (str(UUID(int=i)), f"Card {i}", f"card {i}", None, "normal", None, 1, "Artifact",
         "Original", [], [], [], {}, i, {}, {}, [], [])
        for i in range(1, 101)
    ]
    cursor.__iter__.return_value = rows
    deck = ParsedDeck(
        source_type="text",
        commanders=[RawDeckEntry(name="Commander alias", oracle_id_hint=rows[0][0])],
        mainboard=[RawDeckEntry(name=f"Card {i}") for i in range(2, 101)],
    )
    deck.mainboard[0].oracle_id_hint = "bad-id"
    resolver = CardResolver(CompositeCardCatalog(db, _sample_catalog()))
    commanders, main, missing, _ = resolver.resolve_deck(deck)
    assert not missing and commanders[0].match_method == "oracle_id"
    assert len(main) == 99 and main[0].match_method == "exact_name"
    assert main[0].oracle_text == "Original"
    assert cursor.execute.call_count == 1
    names, ids = cursor.execute.call_args.args[1]
    assert len(names) == 100 and ids == [UUID(int=1)]

    # A new deck gets fresh rows, and the sample fallback can still fill missing names.
    cursor.__iter__.return_value = []
    second = ParsedDeck(source_type="text", mainboard=[RawDeckEntry(name="Sol Ring")])
    _, cards, missing, _ = resolver.resolve_deck(second)
    assert not missing and cards[0].name == "Sol Ring"
    assert cursor.execute.call_count == 2
