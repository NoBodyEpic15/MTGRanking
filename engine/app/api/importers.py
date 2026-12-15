"""FastAPI route for deck importing (`POST /api/v1/import`)."""

from __future__ import annotations

from collections.abc import Iterator

import httpx
from fastapi import APIRouter, Depends, HTTPException

from app.combos.spellbook import compute_deck_hash
from app.config import get_settings
from app.importers.archidekt import fetch_archidekt_deck, is_archidekt_url
from app.importers.models import (
    DeckImportError,
    DeckImportRequest,
    DeckImportResponse,
    ImportErrorDetail,
)
from app.importers.moxfield import fetch_moxfield_deck, is_moxfield_url
from app.importers.resolver import (
    CardCatalog,
    CardResolver,
    InMemoryCardCatalog,
    PostgresCardCatalog,
)
from app.importers.text_parser import parse_decklist_text
from app.importers.validator import validate_commander_deck

router = APIRouter(tags=["importers"])


def get_card_catalog() -> Iterator[CardCatalog]:
    """FastAPI dependency providing a PostgreSQL CardCatalog when configured."""
    db_url = get_settings().database_url.strip()
    if not db_url:
        yield InMemoryCardCatalog()
        return

    catalog = PostgresCardCatalog(db_url)
    try:
        yield catalog
    finally:
        catalog.close()


def get_import_http_client() -> Iterator[httpx.Client]:
    """FastAPI dependency providing a shared HTTP client for deck URL importers."""
    with httpx.Client(timeout=20.0, follow_redirects=True) as client:
        yield client


@router.post(
    "/import",
    response_model=DeckImportResponse,
    responses={
        400: {"model": ImportErrorDetail},
        404: {"model": ImportErrorDetail},
        502: {"model": ImportErrorDetail},
    },
)
def import_deck(
    request: DeckImportRequest,
    catalog: CardCatalog = Depends(get_card_catalog),  # noqa: B008
    http_client: httpx.Client = Depends(get_import_http_client),  # noqa: B008
) -> DeckImportResponse:
    """Import a Commander deck from plain text, Archidekt URL, or Moxfield URL."""
    raw_input = request.input.strip()
    source = request.source

    if source == "auto":
        if is_archidekt_url(raw_input):
            source = "archidekt"
        elif is_moxfield_url(raw_input):
            source = "moxfield"
        elif raw_input.lower().startswith(("http://", "https://")):
            raise HTTPException(
                status_code=400,
                detail=ImportErrorDetail(
                    code="UNSUPPORTED_DECK_URL",
                    message=(
                        "Only Archidekt and Moxfield deck URLs are supported. "
                        "Please export your deck as plain text and paste it directly."
                    ),
                    fallback_action="paste_plain_text",
                ).model_dump(),
            )
        else:
            source = "text"

    try:
        if source == "archidekt":
            parsed = fetch_archidekt_deck(raw_input, http_client=http_client)
        elif source == "moxfield":
            parsed = fetch_moxfield_deck(raw_input, http_client=http_client)
        else:
            parsed = parse_decklist_text(request.input, deck_name=request.deck_name)
    except DeckImportError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.to_detail().model_dump(),
        ) from exc

    if request.deck_name and not parsed.deck_name:
        parsed.deck_name = request.deck_name

    resolver = CardResolver(catalog)
    commanders, mainboard, unresolved_cards, warnings = resolver.resolve_deck(
        parsed,
        commander_overrides=request.commander_overrides,
    )
    legality = validate_commander_deck(commanders, mainboard, existing_warnings=warnings)

    deck_hash = compute_deck_hash(
        mainboard=[c.name or c.input_name for c in mainboard],
        commanders=[c.name or c.input_name for c in commanders],
    )

    return DeckImportResponse(
        source_type=parsed.source_type,
        source_url=parsed.source_url,
        deck_name=parsed.deck_name,
        deck_hash=deck_hash,
        commanders=commanders,
        mainboard=mainboard,
        ignored_cards=parsed.ignored_cards,
        unresolved_cards=unresolved_cards,
        legality=legality,
        warnings=legality.warnings,
    )
