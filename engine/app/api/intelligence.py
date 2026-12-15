"""Query candidate links by canonical deck names without running simulations or Spellbook."""

from collections import defaultdict
from typing import Annotated, Self

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.api.analyze import get_analyze_card_catalog
from app.card_intel.scryfall_parser import normalize_card_name
from app.card_intel.signals import profile
from app.card_intel.strategy import FAMILY, Link, graph
from app.importers.models import RawDeckEntry
from app.importers.resolver import CardCatalog

router = APIRouter(tags=["intelligence"])
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=512)]
CHAIN_LIMIT = 200


class IntelligenceLinkQueryRequest(BaseModel):
    commanders: list[Name] = Field(max_length=2)
    mainboard: list[Name] = Field(max_length=100)
    card_name: Name | None = None
    archetype: Name | None = None
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=200, ge=1, le=500)

    @model_validator(mode="after")
    def check_size(self) -> Self:
        if not 1 <= len(self.commanders) + len(self.mainboard) <= 100:
            raise ValueError("Provide 1 to 100 resolved deck names")
        return self


class IntelligenceLinkQueryResponse(BaseModel):
    total_matching_links: int
    links: list[Link]
    two_hop_chains: list[tuple[str, str, str]]
    chains_truncated: bool


def chains_for_page(links: list[Link], page: list[Link]) -> tuple[list[tuple[str, str, str]], bool]:
    """Extend visible links in both directions across page boundaries, within the family."""
    incoming = defaultdict(dict)
    outgoing = defaultdict(dict)
    for link in links:
        incoming[link.target][link.source] = None
        outgoing[link.source][link.target] = None
    chains = {}
    for link in page:
        a, b = link.source, link.target
        for c in outgoing[b]:
            if c != a:
                chains[a, b, c] = None
        for c in incoming[a]:
            if c != b:
                chains[c, a, b] = None
        if len(chains) > CHAIN_LIMIT:
            return list(chains)[:CHAIN_LIMIT], True
    return list(chains), False


@router.post("/intelligence/links")
def query_links(
    request: IntelligenceLinkQueryRequest,
    catalog: CardCatalog = Depends(get_analyze_card_catalog),  # noqa: B008
) -> IntelligenceLinkQueryResponse:
    """Supply resolved profile names. Unknown names never silently become typo matches."""
    names = {normalize_card_name(n): n for n in request.commanders + request.mainboard}
    leaders = {normalize_card_name(n) for n in request.commanders}
    focus = normalize_card_name(request.card_name) if request.card_name else None
    if focus is not None and focus not in names:
        raise HTTPException(422, "Focus card is outside the supplied deck")
    # Catalogs with request batching can resolve every exact name in one query.
    prepare = getattr(catalog, "for_deck", None)
    if callable(prepare):
        catalog = prepare([RawDeckEntry(name=name) for name in names.values()])
    profiles = []
    missing = []
    for key, name in names.items():
        card = catalog.find_by_normalized_name(key)
        if card is None:
            missing.append(name)
        else:
            profiles.append(profile(card.model_dump(), commander=key in leaders))
    if missing:
        raise HTTPException(422, {"unresolved_names": missing})

    links = graph(profiles, limit=None).links
    if request.archetype:
        links = [
            link for link in links if FAMILY.get(link.channel, link.channel) == request.archetype
        ]
    matches = links
    if focus is not None:
        matches = [
            link
            for link in links
            if focus in (normalize_card_name(link.source), normalize_card_name(link.target))
        ]
    page = matches[request.offset : request.offset + request.limit]
    chains, truncated = chains_for_page(links, page)
    return IntelligenceLinkQueryResponse(
        total_matching_links=len(matches),
        links=page,
        two_hop_chains=chains,
        chains_truncated=truncated,
    )
