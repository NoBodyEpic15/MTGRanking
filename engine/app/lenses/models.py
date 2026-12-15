"""Pydantic models for the context-aware Commander Lens system."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

LensType = Literal[
    "POLYMORPH_CHEAT_LENS",
    "GRAVEYARD_ENGINE_LENS",
    "COST_REDUCTION_LENS",
    "COMMAND_ZONE_VALUE_LENS",
    "STAX_CONTROL_LENS",
]

LensRoleClassification = Literal[
    "enabler",
    "payoff",
    "multiplier",
    "anti_synergy",
    "neutral",
]


class LensRuleModifier(BaseModel):
    """Human-readable explanation of one scoring/curve rule modified by a lens."""

    rule: str
    description: str
    impact: str


class ActiveLens(BaseModel):
    """A Commander Lens activated for the current deck's commander(s)."""

    lens_type: LensType
    display_name: str
    source: Literal["override", "rule_detector", "both"]
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    commanders_matched: list[str] = Field(default_factory=list)
    activation_reasons: list[str] = Field(default_factory=list)
    rule_modifiers: list[LensRuleModifier] = Field(default_factory=list)
    config: dict[str, Any] = Field(default_factory=dict)


class CardLensAdjustment(BaseModel):
    """Per-card curve, role, and synergy adjustments computed by active lenses."""

    card_name: str
    oracle_id: str | None = None
    raw_cmc: float = 0.0
    effective_cmc: float = 0.0
    role_classification: LensRoleClassification = "neutral"
    synergy_delta: float = 0.0
    anti_synergy_reason: str | None = None
    applied_lenses: list[LensType] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class DeckLensEvaluation(BaseModel):
    """Aggregate Commander Lens evaluation across the 99."""

    active_lenses: list[ActiveLens] = Field(default_factory=list)
    card_adjustments: dict[str, CardLensAdjustment] = Field(default_factory=dict)
    raw_avg_cmc: float = 0.0
    effective_avg_cmc: float = 0.0
    enablers: list[str] = Field(default_factory=list)
    payoffs: list[str] = Field(default_factory=list)
    multipliers: list[str] = Field(default_factory=list)
    anti_synergies: list[CardLensAdjustment] = Field(default_factory=list)
    baseline_adjustments: dict[str, float] = Field(default_factory=dict)
