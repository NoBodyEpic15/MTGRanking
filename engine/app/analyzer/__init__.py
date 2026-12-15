"""Commander deck analyzer: WotC Brackets, hypergeometric mana math, 6 pillars, and scoring."""

from app.analyzer.brackets import (
    BRACKET_NAMES,
    evaluate_official_bracket,
    load_brackets_config,
)
from app.analyzer.mana_math import (
    detect_produced_colors,
    evaluate_color_fixing,
    hypergeometric_at_least,
    is_land_card,
    is_untapped_land,
    parse_mana_pips,
)
from app.analyzer.models import (
    BracketMismatchAlert,
    BracketTrigger,
    CardScoreBreakdown,
    ColorFixingMetric,
    DeckAnalysisReport,
    GameChangerCategory,
    GameChangerMatch,
    ImprovementSuggestion,
    ManaCurveBucket,
    OfficialBracketReport,
    PillarContributor,
    PillarScore,
    SimulationMetricsInput,
)
from app.analyzer.pillars import classify_card_roles
from app.analyzer.scoring import analyze_deck

__all__ = [
    "BRACKET_NAMES",
    "BracketMismatchAlert",
    "BracketTrigger",
    "CardScoreBreakdown",
    "ColorFixingMetric",
    "DeckAnalysisReport",
    "GameChangerCategory",
    "GameChangerMatch",
    "ImprovementSuggestion",
    "ManaCurveBucket",
    "OfficialBracketReport",
    "PillarContributor",
    "PillarScore",
    "SimulationMetricsInput",
    "analyze_deck",
    "classify_card_roles",
    "detect_produced_colors",
    "evaluate_color_fixing",
    "evaluate_official_bracket",
    "hypergeometric_at_least",
    "is_land_card",
    "is_untapped_land",
    "load_brackets_config",
    "parse_mana_pips",
]
