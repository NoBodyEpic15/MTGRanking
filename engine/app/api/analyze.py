"""FastAPI route for unified Commander deck analysis (`POST /api/v1/analyze`)."""

from __future__ import annotations

import logging
from collections.abc import Iterator, Sequence
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator

from app.analyzer import DeckAnalysisReport, analyze_deck
from app.analyzer.scoring import FORMULA_VERSION
from app.api.samples import get_sample_card_catalog, get_sample_deck
from app.card_intel.strategy import Intelligence, inspect_deck
from app.combos.spellbook import (
    ComboLookupResponse,
    CommanderSpellbookClient,
    SpellbookLookupError,
    compute_deck_hash,
)
from app.config import get_settings
from app.importers.archidekt import fetch_archidekt_deck, is_archidekt_url
from app.importers.models import (
    CardRecord,
    DeckImportError,
    ImportErrorDetail,
    LegalityReport,
    RawDeckEntry,
    ResolvedDeckCard,
)
from app.importers.moxfield import fetch_moxfield_deck, is_moxfield_url
from app.importers.resolver import (
    CardCatalog,
    CardResolver,
    PostgresCardCatalog,
    for_deck,
)
from app.importers.text_parser import parse_decklist_text
from app.importers.validator import validate_commander_deck
from app.lenses import (
    DeckLensEvaluation,
    detect_commander_lenses,
    evaluate_deck_with_lenses,
)
from app.simulator import BaseSimulator, Config, GoldfishSimulator, from_resolved
from app.simulator.events import EventCurve

logger = logging.getLogger("mtgranking.analyze")

router = APIRouter(tags=["analyze"])


class CompositeCardCatalog:
    """Card catalog wrapper checking primary DB first, falling back to offline sample cards."""

    def __init__(self, primary: CardCatalog, fallback: CardCatalog) -> None:
        self._primary = primary
        self._fallback = fallback

    def for_deck(self, entries: Sequence[RawDeckEntry]) -> CompositeCardCatalog:
        return CompositeCardCatalog(for_deck(self._primary, entries), self._fallback)

    def find_by_oracle_id(self, oracle_id: str) -> CardRecord | None:
        return self._primary.find_by_oracle_id(oracle_id) or self._fallback.find_by_oracle_id(
            oracle_id
        )

    def find_by_normalized_name(self, name_normalized: str) -> CardRecord | None:
        return self._primary.find_by_normalized_name(
            name_normalized
        ) or self._fallback.find_by_normalized_name(name_normalized)

    def find_by_front_face(self, front_face_normalized: str) -> CardRecord | None:
        return self._primary.find_by_front_face(
            front_face_normalized
        ) or self._fallback.find_by_front_face(front_face_normalized)

    def find_by_trigram(
        self, query: str, threshold: float = 0.45
    ) -> tuple[CardRecord, float] | None:
        return self._primary.find_by_trigram(
            query, threshold=threshold
        ) or self._fallback.find_by_trigram(query, threshold=threshold)


class SimulationTurnPoint(BaseModel):
    """Expected available mana at a given turn from Monte Carlo Goldfish simulation."""

    turn: int = Field(..., ge=1)
    avg_mana: float
    p25_mana: float | None = None
    p75_mana: float | None = None


class SimulationReportPayload(BaseModel):
    """Goldfish simulation contract aligned 1:1 with `SimulationReport.payload()`."""

    iterations: int = Field(default=1000, ge=1)
    avg_mana_t2: float = 0.0
    avg_mana_t3: float = 0.0
    avg_mana_t4: float = 0.0
    avg_mana_t5: float = 0.0
    avg_commander_cast_turn: float | None = None
    avg_lens_payoff_turn: float | None = None
    keepable_hand_rate: float = Field(default=0.75, ge=0.0, le=1.0)
    mana_screw_rate: float = Field(default=0.1, ge=0.0, le=1.0)
    mana_flood_rate: float = Field(default=0.1, ge=0.0, le=1.0)
    avg_combo_assembly_turn: float | None = None
    color_hit_rate_t3: float | None = None
    mana_by_turn: list[SimulationTurnPoint] = Field(default_factory=list)


class EventTurnMetric(BaseModel):
    turn: int = Field(ge=1)
    rate: float = Field(ge=0, le=1)
    ci_low: float = Field(ge=0, le=1)
    ci_high: float = Field(ge=0, le=1)


class EventCurveSummary(BaseModel):
    """Cumulative reach and pointwise 95% Wilson intervals for sampling error only."""

    horizon: int = Field(ge=1)
    waiting_turns: float = Field(ge=0)
    median_turn: int | None = None
    checkpoints: list[EventTurnMetric]


def summarize_event(curve: EventCurve | None) -> EventCurveSummary | None:
    if curve is None:
        return None
    points = []
    for turn in range(1, curve.horizon + 1):
        low, high = curve.interval(turn)
        points.append(EventTurnMetric(turn=turn, rate=curve.by(turn), ci_low=low, ci_high=high))
    return EventCurveSummary(
        horizon=curve.horizon, waiting_turns=curve.waiting_turns,
        median_turn=curve.median, checkpoints=points,
    )


class AnalyzeSimulationPayload(SimulationReportPayload):
    """API response simulation payload extending `SimulationReport.payload()` with reach rates."""

    commander_event: EventCurveSummary | None = None
    payoff_event: EventCurveSummary | None = None
    turns: int = Field(default=10, ge=1)
    seed: int | None = None
    commander_cast_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    lens_payoff_rate: float | None = Field(default=None, ge=0.0, le=1.0)


class DeckAnalyzeRequest(BaseModel):
    """Unified request payload for `POST /api/v1/analyze`."""

    decklist_text: str | None = None
    url: str | None = None
    sample_deck_id: str | None = None
    deck_name: str | None = None
    commander_overrides: list[str] = Field(default_factory=list)
    bypass_combo_cache: bool = False

    @model_validator(mode="after")
    def _ensure_input_present(self) -> DeckAnalyzeRequest:
        has_sample = bool(self.sample_deck_id and self.sample_deck_id.strip())
        has_url = bool(self.url and self.url.strip())
        has_text = bool(self.decklist_text and self.decklist_text.strip())
        if not (has_sample or has_url or has_text):
            raise ValueError(
                "Provide at least one of 'decklist_text', 'url', or 'sample_deck_id'."
            )
        return self


class DeckAnalyzeResponse(BaseModel):
    """Full vertical-slice deck analysis response for the MTGRanking dashboard."""

    engine_version: str
    formula_version: str
    combos_status: Literal["ok", "cached", "unavailable", "skipped"]
    intelligence: Intelligence | None = None

    source_type: Literal["text", "archidekt", "moxfield", "sample"]
    sample_deck_id: str | None = None
    source_url: str | None = None
    deck_name: str | None = None
    deck_hash: str
    commanders: list[ResolvedDeckCard] = Field(default_factory=list)
    mainboard: list[ResolvedDeckCard] = Field(default_factory=list)
    ignored_cards: list[RawDeckEntry] = Field(default_factory=list)
    unresolved_cards: list[str] = Field(default_factory=list)
    legality: LegalityReport
    combos: ComboLookupResponse
    combo_warning: str | None = None
    lens_evaluation: DeckLensEvaluation
    analysis: DeckAnalysisReport
    simulation: AnalyzeSimulationPayload | None = None
    simulation_warning: str | None = None


def get_analyze_card_catalog() -> Iterator[CardCatalog]:
    """Yield PostgreSQL+sample composite catalog when DB is configured, else sample catalog."""
    sample_catalog = get_sample_card_catalog()
    db_url = get_settings().database_url.strip()
    if not db_url:
        yield sample_catalog
        return

    pg_catalog = PostgresCardCatalog(db_url)
    try:
        yield CompositeCardCatalog(pg_catalog, sample_catalog)
    finally:
        pg_catalog.close()


def get_analyze_http_client() -> Iterator[httpx.Client]:
    """Provide an HTTP client for Archidekt / Moxfield URL imports."""
    with httpx.Client(timeout=20.0, follow_redirects=True) as client:
        yield client


def get_analyze_spellbook_client() -> Iterator[CommanderSpellbookClient]:
    """Provide a CommanderSpellbookClient configured from runtime settings."""
    yield CommanderSpellbookClient()


def get_analyze_simulator() -> Iterator[BaseSimulator]:
    """Provide a decoupled BaseSimulator implementation (v1: GoldfishSimulator)."""
    yield GoldfishSimulator()


@router.post(
    "/analyze",
    response_model=DeckAnalyzeResponse,
    responses={
        400: {"model": ImportErrorDetail},
        404: {"model": ImportErrorDetail},
        502: {"model": ImportErrorDetail},
    },
)
def analyze_deck_endpoint(
    request: DeckAnalyzeRequest,
    catalog: CardCatalog = Depends(get_analyze_card_catalog),  # noqa: B008
    http_client: httpx.Client = Depends(get_analyze_http_client),  # noqa: B008
    spellbook_client: CommanderSpellbookClient = Depends(  # noqa: B008
        get_analyze_spellbook_client
    ),
    simulator: BaseSimulator = Depends(get_analyze_simulator),  # noqa: B008
) -> DeckAnalyzeResponse:
    """Import, validate, check combos, run Commander Lenses, and analyze a deck."""
    resolved_source_type: Literal["text", "archidekt", "moxfield", "sample"]
    sample_id: str | None = None

    if request.sample_deck_id and request.sample_deck_id.strip():
        sample_id = request.sample_deck_id.strip()
        sample = get_sample_deck(sample_id)
        if sample is None:
            raise HTTPException(
                status_code=404,
                detail=ImportErrorDetail(
                    code="SAMPLE_DECK_NOT_FOUND",
                    message=f"Sample deck '{sample_id}' does not exist.",
                    source="sample",
                ).model_dump(),
            )
        parsed = sample.to_parsed_deck()
        resolved_source_type = "sample"
    else:
        url_candidate = (request.url or "").strip()
        text_candidate = request.decklist_text or ""
        single_line_text = text_candidate.strip()
        if not url_candidate and single_line_text.lower().startswith(("http://", "https://")):
            if "\n" not in single_line_text:
                url_candidate = single_line_text

        try:
            if url_candidate:
                if is_archidekt_url(url_candidate):
                    parsed = fetch_archidekt_deck(url_candidate, http_client=http_client)
                elif is_moxfield_url(url_candidate):
                    parsed = fetch_moxfield_deck(url_candidate, http_client=http_client)
                else:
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
                resolved_source_type = parsed.source_type
            else:
                parsed = parse_decklist_text(text_candidate, deck_name=request.deck_name)
                resolved_source_type = "text"
        except DeckImportError as exc:
            raise HTTPException(
                status_code=exc.status_code,
                detail=exc.to_detail().model_dump(),
            ) from exc

    if request.deck_name and request.deck_name.strip() and not parsed.deck_name:
        parsed.deck_name = request.deck_name.strip()

    resolver = CardResolver(catalog)
    commanders, mainboard, unresolved_cards, warnings = resolver.resolve_deck(
        parsed,
        commander_overrides=request.commander_overrides,
    )
    legality = validate_commander_deck(commanders, mainboard, existing_warnings=warnings)

    commander_names = [c.name or c.input_name for c in commanders]
    mainboard_names = [c.name or c.input_name for c in mainboard]
    deck_hash = compute_deck_hash(mainboard=mainboard_names, commanders=commander_names)

    combos_for_analyzer: ComboLookupResponse | None = None
    combo_warning: str | None = None
    combo_status: Literal["ok", "cached", "unavailable", "skipped"] = "skipped"
    if commander_names or mainboard_names:
        try:
            combos_for_analyzer = spellbook_client.find_combos(
                mainboard=mainboard_names,
                commanders=commander_names,
                bypass_cache=request.bypass_combo_cache,
            )
            combo_status = "cached" if combos_for_analyzer.cached else "ok"
        except SpellbookLookupError as exc:
            combo_status = "unavailable"
            logger.warning("Commander Spellbook lookup failed during /analyze: %s", exc.message)
            combo_warning = (
                f"Commander Spellbook combo lookup unavailable ({exc.message}). "
                "Deck scores were calculated without live Spellbook combo matches."
            )
            combos_for_analyzer = None

    combos_payload = (
        combos_for_analyzer
        if combos_for_analyzer is not None
        else ComboLookupResponse(deck_hash=deck_hash)
    )

    active_lenses = detect_commander_lenses(commanders)
    lens_evaluation = evaluate_deck_with_lenses(
        commanders,
        mainboard,
        active_lenses=active_lenses,
    )
    analysis = analyze_deck(
        commanders,
        mainboard,
        combos=combos_for_analyzer,
        simulation_metrics=None,
        deck_name=parsed.deck_name,
    )

    simulation_payload: AnalyzeSimulationPayload | None = None
    simulation_warning: str | None = None
    sim_config = Config()
    try:
        sim_deck = from_resolved(commanders, mainboard, lens_evaluation)
        sim_report = simulator.simulate(sim_deck, sim_config)
        has_payoff = any(c.payoff and not c.land for c in sim_deck.library)
        base_payload = SimulationReportPayload(**sim_report.payload())
        simulation_payload = AnalyzeSimulationPayload(
            **{
                "turns": len(sim_report.mana_by_turn),
                "seed": sim_config.seed,
                "commander_cast_rate": sim_report.commander_cast_rate,
                "lens_payoff_rate": (
                    sim_report.lens_payoff_rate
                    if has_payoff
                    else None
                ),
                "commander_event": summarize_event(sim_report.commander_curve),
                "payoff_event": summarize_event(sim_report.payoff_curve) if has_payoff else None,
                **base_payload.model_dump(),
            }
        )
    except ValueError as exc:
        logger.info("Skipping goldfish simulation for /analyze: %s", exc)
        simulation_warning = (
            f"Goldfish simulation unavailable ({exc}). Showing static analysis only."
        )

    return DeckAnalyzeResponse(
        engine_version=get_settings().engine_version,
        formula_version=FORMULA_VERSION,
        combos_status=combo_status,
        source_type=resolved_source_type,
        sample_deck_id=sample_id,
        source_url=parsed.source_url,
        deck_name=analysis.deck_name or parsed.deck_name,
        deck_hash=deck_hash,
        commanders=commanders,
        mainboard=mainboard,
        ignored_cards=parsed.ignored_cards,
        unresolved_cards=unresolved_cards,
        legality=legality,
        combos=combos_payload,
        combo_warning=combo_warning,
        lens_evaluation=lens_evaluation,
        analysis=analysis,
        intelligence=(
            inspect_deck(commanders, mainboard) if len(commanders) + len(mainboard) <= 100 else None
        ),
        simulation=simulation_payload,
        simulation_warning=simulation_warning,
    )
