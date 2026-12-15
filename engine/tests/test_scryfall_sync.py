"""Unit and PostgreSQL integration tests for Scryfall parsing and streaming sync."""

from __future__ import annotations

import gzip
import json
import os
from pathlib import Path
from typing import Any

import psycopg
import pytest

from app.card_intel.oracle_tags import TagHierarchy, apply_canonical_role_tags
from app.card_intel.scryfall_parser import normalize_card_name, normalize_scryfall_card
from database.migrate import apply_migrations
from database.sync_scryfall import (
    iter_decompressed_chunks,
    iter_json_records_from_chunks,
    iter_local_records,
    resolve_bulk_download_uri,
    run_sync,
)

OID_SOL_RING = "6ad8011d-3471-4369-9d68-b264cc027487"
OID_DELVER = "edd531b9-f615-4399-8c8c-1c5e18c4acbf"
OID_SEA_GATE = "77777777-7777-4777-8777-777777777771"
OID_BONECRUSHER = "88888888-8888-4888-8888-888888888882"
OID_JACE = "99999999-9999-4999-8999-999999999993"
OID_REVERSIBLE = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa4"

TAG_TUTOR = "11111111-1111-4111-8111-111111111111"
TAG_TUTOR_PERM = "22222222-2222-4222-8222-222222222222"
TAG_TUTOR_CREATURE = "33333333-3333-4333-8333-333333333333"
TAG_MANA_ROCK = "44444444-4444-4444-8444-444444444444"
TAG_LIB_MANIP = "55555555-5555-4555-8555-555555555555"
TAG_POLYMORPH = "66666666-6666-4666-8666-666666666666"
TAG_REP_TOKEN = "77777777-7777-4777-8777-777777777777"
TAG_HATEBEAR = "88888888-8888-4888-8888-888888888888"


def _sample_raw_cards() -> list[dict[str, Any]]:
    return [
        # 1. Normal card: Sol Ring
        {
            "object": "card",
            "oracle_id": OID_SOL_RING,
            "name": "Sol Ring",
            "layout": "normal",
            "mana_cost": "{1}",
            "cmc": 1.0,
            "type_line": "Artifact",
            "oracle_text": "{T}: Add {C}{C}.",
            "colors": [],
            "color_identity": [],
            "keywords": [],
            "legalities": {"commander": "legal", "modern": "not_legal"},
            "edhrec_rank": 1,
            "prices": {"usd": "1.25"},
            "image_uris": {
                "small": "https://cards.scryfall.io/small/sol-ring.jpg",
                "normal": "https://cards.scryfall.io/normal/sol-ring.jpg",
                "art_crop": "https://cards.scryfall.io/art_crop/sol-ring.jpg",
            },
        },
        # 2. Transform DFC (no top-level image_uris, oracle_text, or colors)
        {
            "object": "card",
            "oracle_id": OID_DELVER,
            "name": "Delver of Secrets // Insectile Aberration",
            "layout": "transform",
            "cmc": 1.0,
            "type_line": "Creature — Human Wizard // Creature — Human Insect",
            "color_identity": ["U"],
            "keywords": ["Flying", "Transform"],
            "legalities": {"commander": "legal"},
            "edhrec_rank": 2400,
            "prices": {"usd": "0.50"},
            "card_faces": [
                {
                    "name": "Delver of Secrets",
                    "mana_cost": "{U}",
                    "type_line": "Creature — Human Wizard",
                    "oracle_text": "At the beginning of your upkeep, look at the top card.",
                    "colors": ["U"],
                    "image_uris": {
                        "small": "https://cards.scryfall.io/small/delver-front.jpg",
                        "normal": "https://cards.scryfall.io/normal/delver-front.jpg",
                        "art_crop": "https://cards.scryfall.io/art_crop/delver-front.jpg",
                    },
                },
                {
                    "name": "Insectile Aberration",
                    "mana_cost": "",
                    "type_line": "Creature — Human Insect",
                    "oracle_text": "Flying",
                    "colors": ["U"],
                    "image_uris": {
                        "small": "https://cards.scryfall.io/small/delver-back.jpg",
                        "normal": "https://cards.scryfall.io/normal/delver-back.jpg",
                        "art_crop": "https://cards.scryfall.io/art_crop/delver-back.jpg",
                    },
                },
            ],
        },
        # 3. Modal DFC (Sea Gate Restoration // Sea Gate, Reborn)
        {
            "object": "card",
            "oracle_id": OID_SEA_GATE,
            "name": "Sea Gate Restoration // Sea Gate, Reborn",
            "layout": "modal_dfc",
            "cmc": 7.0,
            "type_line": "Sorcery // Land",
            "color_identity": ["U"],
            "keywords": [],
            "legalities": {"commander": "legal"},
            "edhrec_rank": 420,
            "prices": {"usd": "24.00"},
            "card_faces": [
                {
                    "name": "Sea Gate Restoration",
                    "mana_cost": "{4}{U}{U}{U}",
                    "type_line": "Sorcery",
                    "oracle_text": "You have no maximum hand size. Draw cards equal to...",
                    "colors": ["U"],
                    "image_uris": {
                        "small": "https://cards.scryfall.io/small/seagate-front.jpg",
                        "normal": "https://cards.scryfall.io/normal/seagate-front.jpg",
                        "art_crop": "https://cards.scryfall.io/art_crop/seagate-front.jpg",
                    },
                },
                {
                    "name": "Sea Gate, Reborn",
                    "mana_cost": "",
                    "type_line": "Land",
                    "oracle_text": "As Sea Gate, Reborn enters, you may pay 3 life. {T}: Add {U}.",
                    "colors": [],
                    "image_uris": {
                        "small": "https://cards.scryfall.io/small/seagate-back.jpg",
                        "normal": "https://cards.scryfall.io/normal/seagate-back.jpg",
                        "art_crop": "https://cards.scryfall.io/art_crop/seagate-back.jpg",
                    },
                },
            ],
        },
        # 4. Adventure / Split card (top-level image_uris, oracle_text inside card_faces)
        {
            "object": "card",
            "oracle_id": OID_BONECRUSHER,
            "name": "Bonecrusher Giant // Stomp",
            "layout": "adventure",
            "mana_cost": "{2}{R} // {1}{R}",
            "cmc": 3.0,
            "type_line": "Creature — Giant // Instant — Adventure",
            "colors": ["R"],
            "color_identity": ["R"],
            "keywords": [],
            "legalities": {"commander": "legal"},
            "edhrec_rank": 1500,
            "prices": {"usd": "0.90"},
            "image_uris": {
                "small": "https://cards.scryfall.io/small/bonecrusher.jpg",
                "normal": "https://cards.scryfall.io/normal/bonecrusher.jpg",
                "art_crop": "https://cards.scryfall.io/art_crop/bonecrusher.jpg",
            },
            "card_faces": [
                {
                    "name": "Bonecrusher Giant",
                    "mana_cost": "{2}{R}",
                    "type_line": "Creature — Giant",
                    "oracle_text": "Whenever Bonecrusher Giant becomes the target of a spell...",
                    "colors": ["R"],
                },
                {
                    "name": "Stomp",
                    "mana_cost": "{1}{R}",
                    "type_line": "Instant — Adventure",
                    "oracle_text": "Damage can't be prevented this turn. Stomp deals 2 damage.",
                    "colors": ["R"],
                },
            ],
        },
        # 5. Planeswalker Commander: Jace, Multiverse Architect (multi-byte UTF-8 em-dash too)
        {
            "object": "card",
            "oracle_id": OID_JACE,
            "name": "Jace, Multiverse Architect",
            "layout": "normal",
            "mana_cost": "{2}{U}{U}",
            "cmc": 4.0,
            "type_line": "Legendary Planeswalker — Jace",
            "oracle_text": (
                "+1: Draw two cards, then put a card from your hand on the bottom.\n"
                "−3: Exile another target planeswalker or creature you control. "
                "Reveal cards from the top of your library until you reveal a creature "
                "or planeswalker card.\n"
                "Jace, Multiverse Architect can be your commander."
            ),
            "colors": ["U"],
            "color_identity": ["U"],
            "keywords": [],
            "legalities": {"commander": "legal"},
            "edhrec_rank": 3100,
            "prices": {"usd": "5.50"},
            "image_uris": {
                "small": "https://cards.scryfall.io/small/jace.jpg",
                "normal": "https://cards.scryfall.io/normal/jace.jpg",
                "art_crop": "https://cards.scryfall.io/art_crop/jace.jpg",
            },
        },
        # 6. Reversible card (oracle_id lives on card_faces[0])
        {
            "object": "card",
            "name": "Séance Board // Séance Board",
            "layout": "reversible_card",
            "cmc": 2.0,
            "color_identity": ["B"],
            "legalities": {"commander": "legal"},
            "card_faces": [
                {
                    "oracle_id": OID_REVERSIBLE,
                    "name": "Séance Board",
                    "mana_cost": "{1}{B}",
                    "type_line": "Artifact",
                    "oracle_text": "At the beginning of your end step, if a creature died...",
                    "colors": ["B"],
                    "image_uris": {
                        "small": "https://cards.scryfall.io/small/seance-front.jpg",
                        "normal": "https://cards.scryfall.io/normal/seance-front.jpg",
                        "art_crop": "https://cards.scryfall.io/art_crop/seance-front.jpg",
                    },
                },
                {
                    "oracle_id": OID_REVERSIBLE,
                    "name": "Séance Board",
                    "mana_cost": "{1}{B}",
                    "type_line": "Artifact",
                    "oracle_text": "At the beginning of your end step, if a creature died...",
                    "colors": ["B"],
                    "image_uris": {
                        "small": "https://cards.scryfall.io/small/seance-back.jpg",
                        "normal": "https://cards.scryfall.io/normal/seance-back.jpg",
                        "art_crop": "https://cards.scryfall.io/art_crop/seance-back.jpg",
                    },
                },
            ],
        },
        # 7. Art series entry (no oracle_id -> must be skipped)
        {
            "object": "card",
            "name": "Sol Ring // Sol Ring",
            "layout": "art_series",
            "cmc": 0.0,
        },
    ]


def _sample_raw_tags() -> list[dict[str, Any]]:
    return [
        {
            "object": "tag",
            "id": TAG_TUTOR,
            "slug": "tutor",
            "label": "Tutor",
            "type": "oracle",
            "parent_ids": [],
            "child_ids": [TAG_TUTOR_PERM],
            "taggings": [],
        },
        {
            "object": "tag",
            "id": TAG_TUTOR_PERM,
            "slug": "tutor-permanent",
            "label": "Tutor Permanent",
            "type": "oracle",
            "parent_ids": [TAG_TUTOR],
            "child_ids": [TAG_TUTOR_CREATURE],
            "taggings": [],
        },
        {
            "object": "tag",
            "id": TAG_TUTOR_CREATURE,
            "slug": "tutor-creature",
            "label": "Tutor Creature",
            "type": "oracle",
            "parent_ids": [TAG_TUTOR_PERM],
            "child_ids": [],
            "taggings": [{"oracle_id": OID_DELVER, "weight": "median"}],
        },
        {
            "object": "tag",
            "id": TAG_MANA_ROCK,
            "slug": "mana-rock",
            "label": "Mana Rock",
            "type": "oracle",
            "parent_ids": [],
            "child_ids": [],
            "taggings": [{"oracle_id": OID_SOL_RING, "weight": "very_strong"}],
        },
        {
            "object": "tag",
            "id": TAG_LIB_MANIP,
            "slug": "library-manipulation",
            "label": "Library Manipulation",
            "type": "oracle",
            "parent_ids": [],
            "child_ids": [],
            "taggings": [{"oracle_id": OID_JACE, "weight": "strong"}],
        },
        {
            "object": "tag",
            "id": TAG_POLYMORPH,
            "slug": "polymorph",
            "label": "Polymorph",
            "type": "oracle",
            "parent_ids": [],
            "child_ids": [],
            "taggings": [{"oracle_id": OID_JACE, "weight": "very_strong"}],
        },
        {
            "object": "tag",
            "id": TAG_REP_TOKEN,
            "slug": "repeatable-token-generator",
            "label": "Repeatable Token Generator",
            "type": "oracle",
            "parent_ids": [],
            "child_ids": [],
            "taggings": [{"oracle_id": OID_REVERSIBLE, "weight": "median"}],
        },
        {
            "object": "tag",
            "id": TAG_HATEBEAR,
            "slug": "hatebear",
            "label": "Hatebear",
            "type": "oracle",
            "parent_ids": [],
            "child_ids": [],
            "taggings": [{"oracle_id": OID_BONECRUSHER, "weight": "weak"}],
        },
    ]


def test_normalize_card_name_handles_accents_and_quotes() -> None:
    assert normalize_card_name("  Séance   Board’s  ") == "seance board's"
    assert normalize_card_name("Lim-Dûl’s Vault") == "lim-dul's vault"


def test_normalize_scryfall_card_variants() -> None:
    normalized = [normalize_scryfall_card(c) for c in _sample_raw_cards()[:6]]
    cards = {c["oracle_id"]: c for c in normalized if c is not None}

    # Art series returns None
    assert normalize_scryfall_card(_sample_raw_cards()[6]) is None

    # Transform DFC
    delver = cards[OID_DELVER]
    assert delver is not None
    assert delver["front_face_name"] == "Delver of Secrets"
    assert delver["colors"] == ["U"]
    assert delver["mana_cost"] == "{U}"
    assert "upkeep" in delver["oracle_text"]
    assert "Flying" in delver["oracle_text"]
    assert delver["image_uris"]["normal"] == "https://cards.scryfall.io/normal/delver-front.jpg"
    assert delver["image_uris"]["front"]["small"] == "https://cards.scryfall.io/small/delver-front.jpg"
    assert delver["image_uris"]["back"]["normal"] == "https://cards.scryfall.io/normal/delver-back.jpg"
    assert len(delver["card_faces"]) == 2

    # Modal DFC
    sea_gate = cards[OID_SEA_GATE]
    assert sea_gate is not None
    assert sea_gate["front_face_name"] == "Sea Gate Restoration"
    assert sea_gate["card_faces"][1]["type_line"] == "Land"
    assert (
        sea_gate["image_uris"]["back"]["art_crop"]
        == "https://cards.scryfall.io/art_crop/seagate-back.jpg"
    )

    # Adventure / Split
    bonecrusher = cards[OID_BONECRUSHER]
    assert bonecrusher is not None
    assert bonecrusher["front_face_name"] == "Bonecrusher Giant"
    assert "Stomp deals 2 damage" in bonecrusher["oracle_text"]
    assert bonecrusher["image_uris"]["normal"] == "https://cards.scryfall.io/normal/bonecrusher.jpg"

    # Reversible card
    reversible = cards[OID_REVERSIBLE]
    assert reversible is not None
    assert reversible["oracle_id"] == OID_REVERSIBLE
    assert reversible["name_normalized"] == "seance board // seance board"


def test_tag_hierarchy_parent_expansion_and_cycle_safety() -> None:
    hierarchy = TagHierarchy()
    for tag in _sample_raw_tags():
        hierarchy.add_tag_object(tag)

    # Multi-level parent propagation: tutor-creature -> tutor-permanent -> tutor
    delver_tags = hierarchy.tags_for_oracle_id(OID_DELVER)
    assert delver_tags == ["tutor", "tutor-creature", "tutor-permanent"]

    # Cyclic parent_ids must not infinite-loop
    cyclic_a = "aaaaaaaa-0000-4000-8000-000000000001"
    cyclic_b = "bbbbbbbb-0000-4000-8000-000000000002"
    hierarchy.add_tag_object(
        {
            "id": cyclic_a,
            "slug": "cycle-a",
            "label": "Cycle A",
            "type": "oracle",
            "parent_ids": [cyclic_b],
            "taggings": [{"oracle_id": OID_SEA_GATE}],
        }
    )
    hierarchy.add_tag_object(
        {
            "id": cyclic_b,
            "slug": "cycle-b",
            "label": "Cycle B",
            "type": "oracle",
            "parent_ids": [cyclic_a],
            "taggings": [],
        }
    )
    assert hierarchy.tags_for_oracle_id(OID_SEA_GATE) == ["cycle-a", "cycle-b"]


def test_apply_canonical_role_tags() -> None:
    sol_ring = normalize_scryfall_card(_sample_raw_cards()[0])
    assert sol_ring is not None
    sol_tags = apply_canonical_role_tags(["mana-rock"], sol_ring)
    assert {"fast-mana", "mana-rock", "ramp"}.issubset(set(sol_tags))

    jace = normalize_scryfall_card(_sample_raw_cards()[4])
    assert jace is not None
    jace_tags = apply_canonical_role_tags(["library-manipulation", "polymorph"], jace)
    assert set(jace_tags) == {"library-manipulation", "polymorph", "topdeck-manipulation"}

    bonecrusher = normalize_scryfall_card(_sample_raw_cards()[3])
    assert bonecrusher is not None
    assert set(apply_canonical_role_tags(["hatebear"], bonecrusher)) == {"hatebear", "stax"}

    reversible = normalize_scryfall_card(_sample_raw_cards()[5])
    assert reversible is not None
    assert set(apply_canonical_role_tags(["repeatable-token-generator"], reversible)) == {
        "repeatable-token-generator",
        "token-generator",
    }


def test_streaming_parsers_formats_and_tiny_chunks(tmp_path: Path) -> None:
    raw_cards = _sample_raw_cards()
    expected_names = [c["name"] for c in raw_cards]

    jsonl_text = "\n".join(json.dumps(c, ensure_ascii=False) for c in raw_cards) + "\n"
    json_array_text = json.dumps(raw_cards, ensure_ascii=False, indent=2)

    p_jsonl = tmp_path / "cards.jsonl"
    p_jsonl_gz = tmp_path / "cards.jsonl.gz"
    p_json = tmp_path / "cards.json"
    p_json_gz = tmp_path / "cards.json.gz"

    p_jsonl.write_text(jsonl_text, encoding="utf-8")
    p_jsonl_gz.write_bytes(gzip.compress(jsonl_text.encode("utf-8")))
    p_json.write_text(json_array_text, encoding="utf-8")
    p_json_gz.write_bytes(gzip.compress(json_array_text.encode("utf-8")))

    # Test chunk_size=7 so multi-byte UTF-8 chars ("—", "−", "é") are split mid-byte-sequence.
    for path in (p_jsonl, p_jsonl_gz, p_json, p_json_gz):
        parsed = list(iter_local_records(path, chunk_size=7))
        assert [c["name"] for c in parsed] == expected_names

    # Test multi-member gzip stream handling directly.
    part1 = gzip.compress((json.dumps(raw_cards[0]) + "\n").encode("utf-8"))
    part2 = gzip.compress((json.dumps(raw_cards[1]) + "\n").encode("utf-8"))
    combined = iter_json_records_from_chunks(iter_decompressed_chunks(iter([part1 + part2])))
    assert [c["name"] for c in combined] == expected_names[:2]


def test_resolve_bulk_download_uri_handles_2026_schema() -> None:
    entry_2026 = {
        "type": "oracle_cards",
        "jsonl_download_uri": "https://data.scryfall.io/oracle-cards/test.jsonl.gz",
        "download_uri": None,
    }
    assert (
        resolve_bulk_download_uri(entry_2026)
        == "https://data.scryfall.io/oracle-cards/test.jsonl.gz"
    )
    entry_legacy = {
        "type": "oracle_cards",
        "download_uri": "https://data.scryfall.io/oracle-cards/legacy.json",
    }
    assert (
        resolve_bulk_download_uri(entry_legacy)
        == "https://data.scryfall.io/oracle-cards/legacy.json"
    )


def test_dry_run_deduplicates_and_skips_art_series(tmp_path: Path) -> None:
    cards = _sample_raw_cards()
    # Add duplicate Sol Ring to verify within-batch deduplication.
    cards_with_dup = [cards[0], *cards]

    cards_path = tmp_path / "cards.jsonl.gz"
    tags_path = tmp_path / "tags.jsonl.gz"
    cards_path.write_bytes(
        gzip.compress(("\n".join(json.dumps(c) for c in cards_with_dup) + "\n").encode("utf-8"))
    )
    tags_path.write_bytes(
        gzip.compress(("\n".join(json.dumps(t) for t in _sample_raw_tags()) + "\n").encode("utf-8"))
    )

    result = run_sync(
        local_file=cards_path,
        local_tags_file=tags_path,
        batch_size=20,
        dry_run=True,
    )
    assert result.cards_seen == 8
    assert result.cards_skipped == 1
    assert result.cards_upserted == 6
    assert result.tag_definitions_loaded == 8
    assert result.tags_loaded is True


def test_postgres_migrations_and_idempotent_sync(tmp_path: Path) -> None:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        pytest.skip("DATABASE_URL not set; skipping PostgreSQL integration test.")

    # Verify idempotent migrations
    apply_migrations(database_url)
    second_run = apply_migrations(database_url)
    assert second_run == []

    # Clean test rows if reusing a shared DB
    with psycopg.connect(database_url) as conn:
        with conn.transaction():
            conn.execute("TRUNCATE cards, oracle_tag_definitions, sync_metadata;")

    cards = _sample_raw_cards()
    # Include duplicate Sol Ring in same batch to prove ON CONFLICT batch deduplication works.
    cards_with_dup = [cards[0], *cards]

    cards_path = tmp_path / "oracle_cards.jsonl.gz"
    tags_path = tmp_path / "oracle_tags.jsonl.gz"
    cards_path.write_bytes(
        gzip.compress(("\n".join(json.dumps(c) for c in cards_with_dup) + "\n").encode("utf-8"))
    )
    tags_path.write_bytes(
        gzip.compress(("\n".join(json.dumps(t) for t in _sample_raw_tags()) + "\n").encode("utf-8"))
    )

    res1 = run_sync(
        database_url=database_url,
        local_file=cards_path,
        local_tags_file=tags_path,
        batch_size=3,
    )
    assert res1.cards_upserted == 6
    assert res1.cards_skipped == 1
    assert res1.tag_definitions_loaded == 8

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM cards")
            assert cur.fetchone()[0] == 6

            cur.execute("SELECT COUNT(*) FROM oracle_tag_definitions")
            assert cur.fetchone()[0] == 8

            cur.execute(
                "SELECT oracle_tags, image_uris, card_faces, oracle_text FROM cards "
                "WHERE oracle_id = %s",
                (OID_DELVER,),
            )
            delver_row = cur.fetchone()
            assert delver_row is not None
            assert set(delver_row[0]) == {"tutor", "tutor-creature", "tutor-permanent"}
            assert delver_row[1]["back"]["normal"] == (
                "https://cards.scryfall.io/normal/delver-back.jpg"
            )
            assert len(delver_row[2]) == 2
            assert "Flying" in delver_row[3]

            cur.execute(
                "SELECT oracle_tags FROM cards WHERE oracle_id = %s",
                (OID_JACE,),
            )
            jace_row = cur.fetchone()
            assert jace_row is not None
            assert set(jace_row[0]) == {
                "library-manipulation",
                "polymorph",
                "topdeck-manipulation",
            }

            cur.execute(
                "SELECT source_type, records_processed, status FROM sync_metadata "
                "ORDER BY source_type"
            )
            meta = {r[0]: (r[1], r[2]) for r in cur.fetchall()}
            assert meta["oracle_cards"] == (6, "success")
            assert meta["oracle_tags"] == (8, "success")

    # Re-sync with updated edhrec_rank and --skip-tags -> must preserve existing oracle_tags.
    updated_cards = list(cards)
    updated_sol = dict(updated_cards[0])
    updated_sol["edhrec_rank"] = 2
    updated_cards[0] = updated_sol
    cards_path.write_bytes(
        gzip.compress(("\n".join(json.dumps(c) for c in updated_cards) + "\n").encode("utf-8"))
    )

    res2 = run_sync(
        database_url=database_url,
        local_file=cards_path,
        skip_tags=True,
        batch_size=10,
    )
    assert res2.cards_upserted == 6
    assert res2.tags_loaded is False

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT edhrec_rank, oracle_tags FROM cards WHERE oracle_id = %s",
                (OID_SOL_RING,),
            )
            sol_row = cur.fetchone()
            assert sol_row is not None
            assert sol_row[0] == 2
            assert set(sol_row[1]) == {"fast-mana", "mana-rock", "ramp"}

            cur.execute(
                "SELECT oracle_tags FROM cards WHERE oracle_id = %s",
                (OID_JACE,),
            )
            jace_row_after = cur.fetchone()
            assert jace_row_after is not None
            assert set(jace_row_after[0]) == {
                "library-manipulation",
                "polymorph",
                "topdeck-manipulation",
            }
