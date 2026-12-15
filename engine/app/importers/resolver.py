"""Card resolution against PostgreSQL `cards` (exact, DFC front-face, pg_trgm fallback)."""

from __future__ import annotations

import re
import uuid
from collections.abc import Sequence
from typing import Any, Literal, Protocol

import psycopg

from app.card_intel.scryfall_parser import normalize_card_name
from app.importers.models import (
    CardRecord,
    ImportIssue,
    ParsedDeck,
    RawDeckEntry,
    ResolvedDeckCard,
)

_SINGLE_SLASH_RE = re.compile(r"\s+/\s+")
_TRGM_WORD_RE = re.compile(r"\w+")

_CARD_SELECT_COLUMNS = """
    oracle_id::text,
    name,
    name_normalized,
    front_face_name,
    layout,
    mana_cost,
    cmc,
    type_line,
    oracle_text,
    colors,
    color_identity,
    keywords,
    legalities,
    edhrec_rank,
    prices,
    image_uris,
    card_faces,
    oracle_tags
"""


class CardCatalog(Protocol):
    """Abstract lookup interface for resolving card entries against Scryfall metadata."""

    def find_by_oracle_id(self, oracle_id: str) -> CardRecord | None: ...

    def find_by_normalized_name(self, name_normalized: str) -> CardRecord | None: ...

    def find_by_front_face(self, front_face_normalized: str) -> CardRecord | None: ...

    def find_by_trigram(
        self, query: str, threshold: float = 0.45
    ) -> tuple[CardRecord, float] | None: ...


def _extract_trigrams(text: str) -> set[str]:
    """Build pg_trgm-compatible 3-character word-padded trigrams."""
    words = _TRGM_WORD_RE.findall(text.lower())
    if not words:
        padded = f"  {text.lower()} "
        return {padded[i : i + 3] for i in range(max(0, len(padded) - 2))}
    trigrams: set[str] = set()
    for word in words:
        padded = f"  {word} "
        for i in range(len(padded) - 2):
            trigrams.add(padded[i : i + 3])
    return trigrams


def trigram_similarity(a: str, b: str) -> float:
    """Compute pg_trgm-style Jaccard trigram similarity in [0.0, 1.0]."""
    ta = _extract_trigrams(a)
    tb = _extract_trigrams(b)
    if not ta or not tb:
        return 0.0
    union_len = len(ta | tb)
    return len(ta & tb) / union_len if union_len else 0.0


def _clean_lookup_name(raw_name: str) -> str:
    """Normalize single-slash split/DFC syntax (`Fire / Ice` -> `Fire // Ice`) and spaces."""
    text = raw_name.strip()
    if " // " not in text:
        text = _SINGLE_SLASH_RE.sub(" // ", text)
    return " ".join(text.split())


def _card_record_from_row(row: tuple[Any, ...]) -> CardRecord:
    return CardRecord(
        oracle_id=str(row[0]),
        name=str(row[1]),
        name_normalized=str(row[2]),
        front_face_name=row[3],
        layout=str(row[4] or "normal"),
        mana_cost=row[5],
        cmc=float(row[6] or 0.0),
        type_line=str(row[7] or ""),
        oracle_text=str(row[8] or ""),
        colors=list(row[9] or []),
        color_identity=list(row[10] or []),
        keywords=list(row[11] or []),
        legalities=dict(row[12] or {}),
        edhrec_rank=int(row[13]) if row[13] is not None else None,
        prices=dict(row[14] or {}),
        image_uris=dict(row[15] or {}),
        card_faces=list(row[16] or []),
        oracle_tags=list(row[17] or []),
    )


class InMemoryCardCatalog:
    """In-memory CardCatalog implementation for unit tests and offline mode."""

    def __init__(self, cards: Sequence[CardRecord] = ()) -> None:
        self._cards: list[CardRecord] = list(cards)
        self._by_oracle_id: dict[str, CardRecord] = {}
        self._by_name: dict[str, CardRecord] = {}
        self._by_front_face: dict[str, CardRecord] = {}

        for card in self._cards:
            self._by_oracle_id[card.oracle_id] = card
            norm = card.name_normalized or normalize_card_name(card.name)
            self._by_name.setdefault(norm, card)

            front_candidates: list[str] = []
            if card.front_face_name:
                front_candidates.append(normalize_card_name(card.front_face_name))
            if " // " in norm:
                front_candidates.append(norm.split(" // ", 1)[0].strip())
            for front_key in front_candidates:
                if front_key:
                    self._by_front_face.setdefault(front_key, card)

    def find_by_oracle_id(self, oracle_id: str) -> CardRecord | None:
        return self._by_oracle_id.get(oracle_id)

    def find_by_normalized_name(self, name_normalized: str) -> CardRecord | None:
        return self._by_name.get(name_normalized)

    def find_by_front_face(self, front_face_normalized: str) -> CardRecord | None:
        return self._by_front_face.get(front_face_normalized)

    def find_by_trigram(
        self, query: str, threshold: float = 0.45
    ) -> tuple[CardRecord, float] | None:
        best_card: CardRecord | None = None
        best_score = 0.0
        best_rank = 10**9
        for card in self._cards:
            sim = trigram_similarity(query, card.name)
            if card.front_face_name:
                sim = max(sim, trigram_similarity(query, card.front_face_name))
            if sim < threshold:
                continue
            rank = card.edhrec_rank if card.edhrec_rank is not None else 10**9
            if sim > best_score or (sim == best_score and rank < best_rank):
                best_card = card
                best_score = sim
                best_rank = rank
        if best_card is None:
            return None
        return best_card, best_score


def for_deck(catalog: CardCatalog, entries: Sequence[RawDeckEntry]) -> CardCatalog:
    """Optionally prepare one deck without changing long-lived catalog state."""
    prepare = getattr(catalog, "for_deck", None)
    return prepare(entries) if callable(prepare) else catalog


class _DeckCatalog(InMemoryCardCatalog):
    """Snapshot for exact matches. Partial and fuzzy searches need the full catalog."""

    def __init__(self, cards: Sequence[CardRecord], source: CardCatalog) -> None:
        super().__init__(cards)
        self._source = source

    def find_by_oracle_id(self, oracle_id: str) -> CardRecord | None:
        try:
            return super().find_by_oracle_id(str(uuid.UUID(oracle_id)))
        except (ValueError, TypeError):
            return None

    def find_by_front_face(self, front_face_normalized: str) -> CardRecord | None:
        return self._source.find_by_front_face(front_face_normalized)

    def find_by_trigram(
        self, query: str, threshold: float = 0.45
    ) -> tuple[CardRecord, float] | None:
        return self._source.find_by_trigram(query, threshold=threshold)


class PostgresCardCatalog:
    """PostgreSQL `cards` lookup client with pg_trgm typo fallback."""

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self._conn: psycopg.Connection[Any] | None = None

    def for_deck(self, entries: Sequence[RawDeckEntry]) -> CardCatalog:
        names = {normalize_card_name(_clean_lookup_name(e.name)) for e in entries}
        names.discard("")
        ids = set()
        for entry in entries:
            if entry.oracle_id_hint:
                try:
                    ids.add(uuid.UUID(entry.oracle_id_hint))
                except ValueError:
                    continue
        if not names and not ids:
            return self
        sql = f"""
        SELECT {_CARD_SELECT_COLUMNS}
        FROM cards
        WHERE name_normalized = ANY(%s::text[]) OR oracle_id = ANY(%s::uuid[])
        ORDER BY edhrec_rank ASC NULLS LAST, cards.oracle_id;
        """
        with self._get_conn().cursor() as cur:
            cur.execute(sql, (sorted(names), sorted(ids)))
            return _DeckCatalog([_card_record_from_row(row) for row in cur], self)

    def _get_conn(self) -> psycopg.Connection[Any]:
        if self._conn is None or self._conn.closed:
            self._conn = psycopg.connect(self.database_url, autocommit=True)
        return self._conn

    def close(self) -> None:
        if self._conn is not None and not self._conn.closed:
            self._conn.close()
        self._conn = None

    def __enter__(self) -> PostgresCardCatalog:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def find_by_oracle_id(self, oracle_id: str) -> CardRecord | None:
        try:
            parsed_uuid = str(uuid.UUID(oracle_id))
        except (TypeError, ValueError):
            return None

        sql = f"SELECT {_CARD_SELECT_COLUMNS} FROM cards WHERE oracle_id = %s::uuid LIMIT 1;"
        with self._get_conn().cursor() as cur:
            cur.execute(sql, (parsed_uuid,))
            row = cur.fetchone()
        return _card_record_from_row(row) if row else None

    def find_by_normalized_name(self, name_normalized: str) -> CardRecord | None:
        sql = f"""
        SELECT {_CARD_SELECT_COLUMNS}
        FROM cards
        WHERE name_normalized = %s
        ORDER BY edhrec_rank ASC NULLS LAST, cards.oracle_id
        LIMIT 1;
        """
        with self._get_conn().cursor() as cur:
            cur.execute(sql, (name_normalized,))
            row = cur.fetchone()
        return _card_record_from_row(row) if row else None

    def find_by_front_face(self, front_face_normalized: str) -> CardRecord | None:
        sql = f"""
        SELECT {_CARD_SELECT_COLUMNS}
        FROM cards
        WHERE split_part(name_normalized, ' // ', 1) = %(front)s
           OR (front_face_name IS NOT NULL AND LOWER(front_face_name) = %(front)s)
        ORDER BY edhrec_rank ASC NULLS LAST
        LIMIT 1;
        """
        with self._get_conn().cursor() as cur:
            cur.execute(sql, {"front": front_face_normalized})
            row = cur.fetchone()
        return _card_record_from_row(row) if row else None

    def find_by_trigram(
        self, query: str, threshold: float = 0.45
    ) -> tuple[CardRecord, float] | None:
        use_gin_op = threshold >= 0.3
        where_filter = (
            "(name %% %(q)s OR (front_face_name IS NOT NULL AND front_face_name %% %(q)s)) AND "
            if use_gin_op
            else ""
        )
        sql = f"""
        SELECT {_CARD_SELECT_COLUMNS},
               GREATEST(
                   similarity(name, %(q)s),
                   COALESCE(similarity(front_face_name, %(q)s), 0.0)
               ) AS sim
        FROM cards
        WHERE {where_filter}GREATEST(
            similarity(name, %(q)s),
            COALESCE(similarity(front_face_name, %(q)s), 0.0)
        ) >= %(threshold)s
        ORDER BY sim DESC, edhrec_rank ASC NULLS LAST
        LIMIT 1;
        """
        with self._get_conn().cursor() as cur:
            cur.execute(sql, {"q": query, "threshold": threshold})
            row = cur.fetchone()
        if not row:
            return None
        return _card_record_from_row(row[:18]), float(row[18])


def _build_resolved_card(
    *,
    entry: RawDeckEntry,
    section: Literal["commander", "mainboard"],
    card: CardRecord | None,
    match_method: Literal["oracle_id", "exact_name", "front_face", "trigram", "unresolved"],
    similarity: float | None = None,
) -> ResolvedDeckCard:
    if card is None:
        return ResolvedDeckCard(
            input_name=entry.name,
            quantity=entry.quantity,
            section=section,
            resolved=False,
            match_method="unresolved",
            similarity=None,
            name=entry.name,
        )
    return ResolvedDeckCard(
        input_name=entry.name,
        quantity=entry.quantity,
        section=section,
        resolved=True,
        match_method=match_method,
        similarity=similarity,
        oracle_id=card.oracle_id,
        name=card.name,
        front_face_name=card.front_face_name,
        layout=card.layout,
        mana_cost=card.mana_cost,
        cmc=card.cmc,
        type_line=card.type_line,
        oracle_text=card.oracle_text,
        colors=list(card.colors),
        color_identity=list(card.color_identity),
        keywords=list(card.keywords),
        legalities=dict(card.legalities),
        edhrec_rank=card.edhrec_rank,
        prices=dict(card.prices),
        image_uris=dict(card.image_uris),
        card_faces=list(card.card_faces),
        oracle_tags=list(card.oracle_tags),
    )


def _consolidate_resolved_cards(cards: Sequence[ResolvedDeckCard]) -> list[ResolvedDeckCard]:
    by_key: dict[str, ResolvedDeckCard] = {}
    for item in cards:
        if item.resolved and item.oracle_id:
            key = f"oid:{item.oracle_id}"
        else:
            key = f"raw:{normalize_card_name(item.input_name)}"
        existing = by_key.get(key)
        if existing is None:
            by_key[key] = item.model_copy()
        else:
            existing.quantity += item.quantity
    return list(by_key.values())


def _matches_override(card: ResolvedDeckCard, override_norm: str) -> bool:
    candidates = [card.input_name]
    if card.name:
        candidates.append(card.name)
    if card.front_face_name:
        candidates.append(card.front_face_name)
    for candidate in candidates:
        cand_norm = normalize_card_name(candidate)
        if cand_norm == override_norm:
            return True
        if " // " in cand_norm and cand_norm.split(" // ", 1)[0].strip() == override_norm:
            return True
    return False


class CardResolver:
    """Resolve raw deck entries against a CardCatalog with DFC and trigram fallback."""

    def __init__(self, catalog: CardCatalog, trigram_threshold: float = 0.45) -> None:
        self.catalog = catalog
        self.trigram_threshold = trigram_threshold

    def resolve_entry(
        self,
        entry: RawDeckEntry,
        section: Literal["commander", "mainboard"],
    ) -> tuple[ResolvedDeckCard, list[ImportIssue]]:
        warnings: list[ImportIssue] = []
        cleaned = _clean_lookup_name(entry.name)
        normalized = normalize_card_name(cleaned)

        if entry.oracle_id_hint:
            by_oid = self.catalog.find_by_oracle_id(entry.oracle_id_hint)
            if by_oid is not None:
                return (
                    _build_resolved_card(
                        entry=entry, section=section, card=by_oid, match_method="oracle_id"
                    ),
                    warnings,
                )

        if normalized:
            by_name = self.catalog.find_by_normalized_name(normalized)
            if by_name is not None:
                return (
                    _build_resolved_card(
                        entry=entry, section=section, card=by_name, match_method="exact_name"
                    ),
                    warnings,
                )

            front_candidate = (
                normalized.split(" // ", 1)[0].strip() if " // " in normalized else normalized
            )
            by_front = self.catalog.find_by_front_face(front_candidate)
            if by_front is not None:
                return (
                    _build_resolved_card(
                        entry=entry, section=section, card=by_front, match_method="front_face"
                    ),
                    warnings,
                )

            trigram_hit = self.catalog.find_by_trigram(cleaned, threshold=self.trigram_threshold)
            if trigram_hit is not None:
                matched_card, sim = trigram_hit
                warnings.append(
                    ImportIssue(
                        code="FUZZY_MATCH",
                        severity="warning",
                        message=(
                            f"Matched '{entry.name}' to '{matched_card.name}' "
                            f"via fuzzy search (similarity {sim:.2f})."
                        ),
                        card_name=entry.name,
                    )
                )
                return (
                    _build_resolved_card(
                        entry=entry,
                        section=section,
                        card=matched_card,
                        match_method="trigram",
                        similarity=round(sim, 4),
                    ),
                    warnings,
                )

        warnings.append(
            ImportIssue(
                code="CARD_NOT_FOUND",
                severity="warning",
                message=f"Could not find card '{entry.name}' in the Scryfall catalog.",
                card_name=entry.name,
            )
        )
        return (
            _build_resolved_card(
                entry=entry, section=section, card=None, match_method="unresolved"
            ),
            warnings,
        )

    def resolve_deck(
        self,
        parsed: ParsedDeck,
        commander_overrides: Sequence[str] | None = None,
    ) -> tuple[list[ResolvedDeckCard], list[ResolvedDeckCard], list[str], list[ImportIssue]]:
        entries = [*parsed.commanders, *parsed.mainboard]
        entries.extend(RawDeckEntry(name=name) for name in commander_overrides or ())
        resolver = CardResolver(for_deck(self.catalog, entries), self.trigram_threshold)
        warnings: list[ImportIssue] = list(parsed.parse_warnings)

        commanders_raw: list[ResolvedDeckCard] = []
        for entry in parsed.commanders:
            resolved, entry_warnings = resolver.resolve_entry(entry, section="commander")
            commanders_raw.append(resolved)
            warnings.extend(entry_warnings)

        mainboard_raw: list[ResolvedDeckCard] = []
        for entry in parsed.mainboard:
            resolved, entry_warnings = resolver.resolve_entry(entry, section="mainboard")
            mainboard_raw.append(resolved)
            warnings.extend(entry_warnings)

        commanders = _consolidate_resolved_cards(commanders_raw)
        mainboard = _consolidate_resolved_cards(mainboard_raw)

        if commander_overrides:
            for override_name in commander_overrides:
                cleaned_override = _clean_lookup_name(override_name)
                if not cleaned_override:
                    continue
                override_norm = normalize_card_name(cleaned_override)

                if any(_matches_override(c, override_norm) for c in commanders):
                    continue

                moved = False
                updated_main: list[ResolvedDeckCard] = []
                for card in mainboard:
                    if not moved and _matches_override(card, override_norm):
                        promoted = card.model_copy(update={"quantity": 1, "section": "commander"})
                        commanders.append(promoted)
                        if card.quantity > 1:
                            updated_main.append(
                                card.model_copy(update={"quantity": card.quantity - 1})
                            )
                        moved = True
                    else:
                        updated_main.append(card)
                mainboard = updated_main

                if not moved:
                    resolved_cmd, cmd_warnings = resolver.resolve_entry(
                        RawDeckEntry(name=cleaned_override, quantity=1, section="commander"),
                        section="commander",
                    )
                    commanders.append(resolved_cmd)
                    warnings.extend(cmd_warnings)

            commanders = _consolidate_resolved_cards(commanders)
            mainboard = _consolidate_resolved_cards(mainboard)

        unresolved_cards = sorted(
            {c.input_name for c in [*commanders, *mainboard] if not c.resolved}
        )
        return commanders, mainboard, unresolved_cards, warnings
