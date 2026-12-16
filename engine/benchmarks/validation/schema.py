"""Typed schemas for independent Level A-E card mechanics validation."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

EvaluationLevel = Literal[
    "A_oracle_interpretation",
    "B_structured_representation",
    "C_legal_action",
    "D_effect_resolution",
    "E_contextual_interaction",
]

MechanicCategory = Literal[
    "mana_and_ramp",
    "draw_and_card_advantage",
    "removal_and_protection",
    "sacrifice_and_death_triggers",
    "tokens_and_creature_types",
    "counters_and_stat_mods",
    "equipment_and_auras",
    "graveyard_and_recursion",
    "replacement_effects",
    "conditional_abilities",
    "alternative_costs",
    "activated_and_triggered",
    "multi_face_cards",
    "positive_synergies",
    "anti_synergies",
]

ALL_LEVELS: tuple[EvaluationLevel, ...] = (
    "A_oracle_interpretation",
    "B_structured_representation",
    "C_legal_action",
    "D_effect_resolution",
    "E_contextual_interaction",
)

ALL_CATEGORIES: tuple[MechanicCategory, ...] = (
    "mana_and_ramp",
    "draw_and_card_advantage",
    "removal_and_protection",
    "sacrifice_and_death_triggers",
    "tokens_and_creature_types",
    "counters_and_stat_mods",
    "equipment_and_auras",
    "graveyard_and_recursion",
    "replacement_effects",
    "conditional_abilities",
    "alternative_costs",
    "activated_and_triggered",
    "multi_face_cards",
    "positive_synergies",
    "anti_synergies",
)

SupportStatus = Literal[
    "supported",
    "known_bug",
    "known_limitation",
    "unsupported_mechanic",
]

Polarity = Literal["positive", "negative"]

Outcome = Literal["TP", "FP", "TN", "FN", "ABSTAIN", "UNSUPPORTED"]


class ValidationCase(BaseModel):
    """Single independent test fixture anchored to Scryfall Oracle wording & MTG rules."""

    id: str = Field(..., min_length=3)
    title: str = Field(..., min_length=3)
    category: MechanicCategory
    level: EvaluationLevel
    polarity: Polarity
    support_status: SupportStatus
    evaluator_kind: str = Field(..., min_length=3)
    source_cards: list[dict[str, Any]] = Field(..., min_length=1)
    setup: dict[str, Any] = Field(default_factory=dict)
    expected: dict[str, Any] = Field(default_factory=dict)
    rules_rationale: str = Field(..., min_length=8)
    tracking_note: str = ""


class CaseResult(BaseModel):
    """Evaluation output for a single ValidationCase."""

    id: str
    title: str
    category: MechanicCategory
    level: EvaluationLevel
    polarity: Polarity
    support_status: SupportStatus
    evaluator_kind: str
    outcome: Outcome
    passed: bool
    reason: str
    observed: Any = None


class MetricBucket(BaseModel):
    """Confusion-matrix + abstention + coverage metrics for a slice of cases."""

    label: str
    total: int
    tp: int
    fp: int
    tn: int
    fn: int
    abstained: int
    abstained_positive: int
    abstained_negative: int
    unsupported: int
    precision: float | None
    recall: float | None
    supported_recall: float | None
    abstention_rate: float
    unsupported_rate: float
    attempted_coverage: float
    supported_pass_rate: float
    attempted_accuracy: float | None


class ValidationReport(BaseModel):
    """Complete metrics and per-case results for an evaluation corpus."""

    corpus_name: str
    case_count: int
    overall: MetricBucket
    by_level: dict[str, MetricBucket]
    by_category: dict[str, MetricBucket]
    results: list[CaseResult]
