"""Pydantic schemas for WotC Commander Brackets, 6-pillar scoring, and deck analysis reports."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.lenses.models import ActiveLens, LensRoleClassification, LensType

GameChangerCategory = Literal[
    "permanent_fast_mana",
    "tutors",
    "disruption",
    "resource_advantage",
    "combo_pieces",
]


class GameChangerMatch(BaseModel):
    """A Game Changer card detected in the deck."""

    name: str
    category: GameChangerCategory
    is_permanent_fast_mana: bool = False


class BracketTrigger(BaseModel):
    """Exact card, combo, or structural rule pushing the deck to a Bracket Floor."""

    rule: str
    minimum_bracket: int = Field(..., ge=1, le=5)
    message: str
    cards: list[str] = Field(default_factory=list)


class OfficialBracketReport(BaseModel):
    """Deterministic Official WotC Commander Bracket evaluation (Dec 2026 ruleset)."""

    ruleset_version: str = "2026-12-14"
    official_bracket: int = Field(..., ge=1, le=5)
    bracket_name: str
    allowed_in_bracket_1: bool = False
    game_changer_count: int = 0
    permanent_fast_mana_count: int = 0
    game_changers: list[GameChangerMatch] = Field(default_factory=list)
    two_card_combo_ids: list[str] = Field(default_factory=list)
    mass_land_denial_cards: list[str] = Field(default_factory=list)
    extra_turn_cards: list[str] = Field(default_factory=list)
    multi_extra_turn_intent: bool = False
    reasons: list[BracketTrigger] = Field(default_factory=list)
    downgrade_suggestions: list[str] = Field(default_factory=list)


class SimulationMetricsInput(BaseModel):
    """Optional Track B Monte Carlo SimulationReport adapter passed into the analyzer."""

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


class PillarContributor(BaseModel):
    """Transparent per-card or per-factor entry explaining a pillar's score."""

    name: str
    impact: float
    reason: str


class PillarScore(BaseModel):
    """Score (0.0 - 10.0) and transparent explanation for one evaluation pillar."""

    key: Literal[
        "card_quality",
        "synergy",
        "wincons_combos",
        "effective_speed",
        "interaction_resilience",
        "mana_base_consistency",
    ]
    label: str
    score: float = Field(..., ge=0.0, le=10.0)
    weight: float = Field(..., ge=0.0, le=1.0)
    summary: str
    formula: str
    used_simulation: bool = False
    contributors: list[PillarContributor] = Field(default_factory=list)


class ColorFixingMetric(BaseModel):
    """Hypergeometric color source analysis for one color in the commander's identity."""

    color: str
    pip_count: int
    sources: int
    recommended_sources: int
    prob_1_by_turn_3: float = Field(..., ge=0.0, le=1.0)
    prob_2_by_turn_4: float = Field(..., ge=0.0, le=1.0)
    status: Literal["healthy", "tight", "shortage"]


class ManaCurveBucket(BaseModel):
    """Count of nonland spells at each CMC bucket comparing Raw CMC vs Effective CMC."""

    cmc_label: str
    raw_count: int
    effective_count: int


class CardScoreBreakdown(BaseModel):
    """Transparent per-card scoring summary for UI deck inspection and math drawer."""

    name: str
    section: Literal["commander", "mainboard"]
    quantity: int = 1
    raw_cmc: float = 0.0
    effective_cmc: float = 0.0
    roles: list[str] = Field(default_factory=list)
    lens_role: LensRoleClassification = "neutral"
    synergy_delta: float = 0.0
    quality_score: float = 0.0
    applied_lenses: list[LensType] = Field(default_factory=list)
    anti_synergy_reason: str | None = None
    notes: list[str] = Field(default_factory=list)


class ImprovementSuggestion(BaseModel):
    """Concrete, actionable deck improvement or bracket-compliance recommendation."""

    category: Literal[
        "anti_synergy",
        "bracket_compliance",
        "mana_base",
        "interaction",
        "card_draw",
        "synergy",
        "wincon",
    ]
    priority: Literal["high", "medium", "low"]
    title: str
    description: str
    target_cards: list[str] = Field(default_factory=list)


class BracketMismatchAlert(BaseModel):
    """Alert comparing Official WotC Bracket Floor vs Effective Play Bracket."""

    has_mismatch: bool
    direction: Literal["aligned", "over_bracketed", "under_bracketed"]
    headline: str
    explanation: str


class DeckAnalysisReport(BaseModel):
    """Complete Three-Layer Commander Deck Analysis output."""

    deck_name: str | None = None
    power_rating: float = Field(..., ge=0.0, le=10.0)
    deckbuilding_score: float = Field(..., ge=0.0, le=100.0)
    official_bracket: OfficialBracketReport
    effective_bracket: int = Field(..., ge=1, le=5)
    effective_bracket_name: str
    mismatch_alert: BracketMismatchAlert
    active_lenses: list[ActiveLens] = Field(default_factory=list)
    raw_avg_cmc: float = 0.0
    effective_avg_cmc: float = 0.0
    pillars: list[PillarScore] = Field(default_factory=list)
    mana_curve: list[ManaCurveBucket] = Field(default_factory=list)
    color_fixing: list[ColorFixingMetric] = Field(default_factory=list)
    untapped_land_ratio: float = 0.0
    total_lands: int = 0
    role_counts: dict[str, int] = Field(default_factory=dict)
    anti_synergies: list[CardScoreBreakdown] = Field(default_factory=list)
    top_synergy_cards: list[CardScoreBreakdown] = Field(default_factory=list)
    card_breakdowns: list[CardScoreBreakdown] = Field(default_factory=list)
    improvements: list[ImprovementSuggestion] = Field(default_factory=list)
    used_simulation: bool = False
