"""FastAPI route for Commander Spellbook combo lookup (`POST /api/v1/combos`)."""

from __future__ import annotations

from collections.abc import Iterator

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.combos.spellbook import (
    ComboLookupRequest,
    ComboLookupResponse,
    CommanderSpellbookClient,
    SpellbookLookupError,
)

router = APIRouter(tags=["combos"])


class ComboErrorDetail(BaseModel):
    """Structured error response for combo lookup failures."""

    code: str
    message: str


def get_spellbook_client() -> Iterator[CommanderSpellbookClient]:
    """FastAPI dependency providing a CommanderSpellbookClient instance."""
    yield CommanderSpellbookClient()


@router.post(
    "/combos",
    response_model=ComboLookupResponse,
    responses={502: {"model": ComboErrorDetail}},
)
def lookup_combos(
    request: ComboLookupRequest,
    client: CommanderSpellbookClient = Depends(get_spellbook_client),  # noqa: B008
) -> ComboLookupResponse:
    """Query Commander Spellbook (using PostgreSQL `combo_cache`) for deck combos."""
    try:
        return client.find_combos(
            mainboard=request.mainboard,
            commanders=request.commanders,
            bypass_cache=request.bypass_cache,
        )
    except SpellbookLookupError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=ComboErrorDetail(
                code="SPELLBOOK_LOOKUP_FAILED",
                message=exc.message,
            ).model_dump(),
        ) from exc
