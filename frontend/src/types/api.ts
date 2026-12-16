export type SectionName = "commander" | "mainboard" | "sideboard" | "maybeboard";
export type SourceType = "text" | "archidekt" | "moxfield";
export type AnalyzeSourceType = SourceType | "sample";
export type ImportSourceInput = "auto" | SourceType;
export type MatchMethod =
  | "oracle_id"
  | "exact_name"
  | "front_face"
  | "trigram"
  | "unresolved";

export interface HealthResponse {
  status: string;
  version: string;
  database: string;
}

export interface ImportIssue {
  code: string;
  severity: "error" | "warning";
  message: string;
  card_name: string | null;
}

export interface ImportErrorDetail {
  code: string;
  message: string;
  fallback_action: string | null;
  source: string | null;
}

export interface RawDeckEntry {
  name: string;
  quantity: number;
  section: SectionName;
  oracle_id_hint: string | null;
  raw_line: string | null;
}

export interface CardImageSizes {
  small?: string;
  normal?: string;
  art_crop?: string;
}

export interface CardImageUris extends CardImageSizes {
  front?: CardImageSizes;
  back?: CardImageSizes;
}

export interface CardFace {
  name: string;
  mana_cost: string | null;
  type_line: string;
  oracle_text: string;
  colors?: string[];
  image_uris: CardImageSizes;
}

export interface ResolvedDeckCard {
  input_name: string;
  quantity: number;
  section: "commander" | "mainboard";
  resolved: boolean;
  match_method: MatchMethod;
  similarity: number | null;
  oracle_id: string | null;
  name: string | null;
  front_face_name: string | null;
  layout: string;
  mana_cost: string | null;
  cmc: number;
  type_line: string;
  oracle_text: string;
  colors: string[];
  color_identity: string[];
  keywords: string[];
  legalities: Record<string, string>;
  edhrec_rank: number | null;
  prices: Record<string, string | null>;
  image_uris: CardImageUris;
  card_faces: CardFace[];
  oracle_tags: string[];
}

export interface LegalityReport {
  is_legal: boolean;
  total_cards: number;
  commander_count: number;
  mainboard_count: number;
  color_identity: string[];
  errors: ImportIssue[];
  warnings: ImportIssue[];
}

export interface DeckImportRequest {
  input: string;
  source?: ImportSourceInput;
  commander_overrides?: string[] | null;
  deck_name?: string | null;
}

export interface DeckImportResponse {
  source_type: SourceType;
  source_url: string | null;
  deck_name: string | null;
  deck_hash: string;
  commanders: ResolvedDeckCard[];
  mainboard: ResolvedDeckCard[];
  ignored_cards: RawDeckEntry[];
  unresolved_cards: string[];
  legality: LegalityReport;
  warnings: ImportIssue[];
}

export interface ComboPiece {
  name: string;
  oracle_id: string | null;
  quantity: number;
  must_be_commander: boolean;
  is_in_deck: boolean;
  is_commander: boolean;
  image_uri: string | null;
}

export interface ComboEntry {
  id: string;
  piece_count: number;
  pieces: ComboPiece[];
  template_requirements: string[];
  missing_cards: string[];
  uses_commander: boolean;
  identity: string;
  mana_needed: string;
  prerequisites: string[];
  description: string;
  produces: string[];
  bracket_tag: string | null;
  popularity: number | null;
  salt: number | null;
}

export interface ComboLookupRequest {
  commanders: string[];
  mainboard: string[];
  bypass_cache?: boolean;
}

export interface ComboLookupResponse {
  deck_hash: string;
  cached: boolean;
  total_exact_combos: number;
  total_near_combos: number;
  commander_combo_count: number;
  two_card_combos: ComboEntry[];
  three_card_combos: ComboEntry[];
  four_plus_card_combos: ComboEntry[];
  near_combos: ComboEntry[];
}

// --- Step 3: Commander Lenses & Three-Layer Analyzer ---

export type LensType =
  | "POLYMORPH_CHEAT_LENS"
  | "GRAVEYARD_ENGINE_LENS"
  | "COST_REDUCTION_LENS"
  | "COMMAND_ZONE_VALUE_LENS"
  | "STAX_CONTROL_LENS";

export type LensRoleClassification =
  | "enabler"
  | "payoff"
  | "multiplier"
  | "anti_synergy"
  | "neutral";

export interface LensRuleModifier {
  rule: string;
  description: string;
  impact: string;
}

export interface ActiveLens {
  lens_type: LensType;
  display_name: string;
  source: "override" | "rule_detector" | "both";
  confidence: number;
  commanders_matched: string[];
  activation_reasons: string[];
  rule_modifiers: LensRuleModifier[];
  config: Record<string, unknown>;
}

export interface CardLensAdjustment {
  card_name: string;
  oracle_id: string | null;
  raw_cmc: number;
  effective_cmc: number;
  role_classification: LensRoleClassification;
  synergy_delta: number;
  anti_synergy_reason: string | null;
  applied_lenses: LensType[];
  notes: string[];
}

export interface DeckLensEvaluation {
  active_lenses: ActiveLens[];
  card_adjustments: Record<string, CardLensAdjustment>;
  raw_avg_cmc: number;
  effective_avg_cmc: number;
  enablers: string[];
  payoffs: string[];
  multipliers: string[];
  anti_synergies: CardLensAdjustment[];
  baseline_adjustments: Record<string, number>;
}

export type GameChangerCategory =
  | "permanent_fast_mana"
  | "tutors"
  | "disruption"
  | "resource_advantage"
  | "combo_pieces";

export interface GameChangerMatch {
  name: string;
  category: GameChangerCategory;
  is_permanent_fast_mana: boolean;
}

export interface BracketTrigger {
  rule: string;
  minimum_bracket: number;
  message: string;
  cards: string[];
}

export interface OfficialBracketReport {
  ruleset_version: string;
  official_bracket: number;
  bracket_name: string;
  allowed_in_bracket_1: boolean;
  game_changer_count: number;
  permanent_fast_mana_count: number;
  game_changers: GameChangerMatch[];
  two_card_combo_ids: string[];
  mass_land_denial_cards: string[];
  extra_turn_cards: string[];
  multi_extra_turn_intent: boolean;
  reasons: BracketTrigger[];
  downgrade_suggestions: string[];
}

export type PillarKey =
  | "card_quality"
  | "synergy"
  | "wincons_combos"
  | "effective_speed"
  | "interaction_resilience"
  | "mana_base_consistency";

export interface PillarContributor {
  name: string;
  impact: number;
  reason: string;
}

export interface PillarScore {
  key: PillarKey;
  label: string;
  score: number;
  weight: number;
  summary: string;
  formula: string;
  used_simulation: boolean;
  contributors: PillarContributor[];
}

export interface ColorFixingMetric {
  color: string;
  pip_count: number;
  sources: number;
  recommended_sources: number;
  prob_1_by_turn_3: number;
  prob_2_by_turn_4: number;
  status: "healthy" | "tight" | "shortage";
}

export interface ManaCurveBucket {
  cmc_label: string;
  raw_count: number;
  effective_count: number;
}

export interface CardScoreBreakdown {
  name: string;
  section: "commander" | "mainboard";
  quantity: number;
  raw_cmc: number;
  effective_cmc: number;
  roles: string[];
  lens_role: LensRoleClassification;
  synergy_delta: number;
  quality_score: number;
  applied_lenses: LensType[];
  anti_synergy_reason: string | null;
  notes: string[];
}

export type ImprovementCategory =
  | "anti_synergy"
  | "bracket_compliance"
  | "mana_base"
  | "interaction"
  | "card_draw"
  | "synergy"
  | "wincon";

export interface ImprovementSuggestion {
  category: ImprovementCategory;
  priority: "high" | "medium" | "low";
  title: string;
  description: string;
  target_cards: string[];
}

export interface BracketMismatchAlert {
  has_mismatch: boolean;
  direction: "aligned" | "over_bracketed" | "under_bracketed";
  headline: string;
  explanation: string;
}

export interface DeckAnalysisReport {
  deck_name: string | null;
  power_rating: number;
  deckbuilding_score: number;
  official_bracket: OfficialBracketReport;
  effective_bracket: number;
  effective_bracket_name: string;
  mismatch_alert: BracketMismatchAlert;
  active_lenses: ActiveLens[];
  raw_avg_cmc: number;
  effective_avg_cmc: number;
  pillars: PillarScore[];
  mana_curve: ManaCurveBucket[];
  color_fixing: ColorFixingMetric[];
  untapped_land_ratio: number;
  total_lands: number;
  role_counts: Record<string, number>;
  anti_synergies: CardScoreBreakdown[];
  top_synergy_cards: CardScoreBreakdown[];
  card_breakdowns: CardScoreBreakdown[];
  improvements: ImprovementSuggestion[];
  used_simulation: boolean;
}

// --- Step 4: Samples, Analyze & Simulation Contracts ---

export interface SampleDeckSummary {
  id: string;
  title: string;
  subtitle: string;
  target_bracket: number;
  commanders: string[];
  color_identity: string[];
  highlight: string;
  preview_image_uri: string | null;
  card_count: number;
  decklist_text: string;
}

export interface SampleDeckListResponse {
  samples: SampleDeckSummary[];
}

export interface SimulationTurnPoint {
  turn: number;
  avg_mana: number;
  p25_mana: number | null;
  p75_mana: number | null;
}

export interface EventTurnMetric {
  turn: number;
  rate: number;
  ci_low: number;
  ci_high: number;
}

export interface EventCurveSummary {
  horizon: number;
  waiting_turns: number;
  median_turn: number | null;
  checkpoints: EventTurnMetric[];
}

export interface ScenarioSimulationResult {
  scenario_id: string;
  iterations: number;
  commander_cast_rate: number | null;
  commander_recast_rate: number | null;
  post_wipe_mana_t6: number | null;
  protection_saves: number;
  limitations: string[];
}

export interface SimulationReportPayload {
  iterations: number;
  turns: number;
  seed: number | null;
  avg_mana_t2: number;
  avg_mana_t3: number;
  avg_mana_t4: number;
  avg_mana_t5: number;
  commander_cast_rate: number | null;
  lens_payoff_rate: number | null;
  avg_commander_cast_turn: number | null;
  avg_lens_payoff_turn: number | null;
  keepable_hand_rate: number;
  mana_screw_rate: number;
  mana_flood_rate: number;
  avg_combo_assembly_turn: number | null;
  color_hit_rate_t3: number | null;
  mana_by_turn: SimulationTurnPoint[];
  commander_event?: EventCurveSummary | null;
  payoff_event?: EventCurveSummary | null;
  scenarios?: Record<string, ScenarioSimulationResult> | null;
}

export interface DeckAnalyzeRequest {
  decklist_text?: string | null;
  url?: string | null;
  sample_deck_id?: string | null;
  deck_name?: string | null;
  commander_overrides?: string[];
  bypass_combo_cache?: boolean;
}

export type IntelligenceActivationSpeed =
  | "instant_speed"
  | "sorcery_speed"
  | "triggered"
  | "static"
  | "mixed";

export interface IntelligenceSignal {
  channel: string;
  direction: "provides" | "uses";
  evidence: string;
  origin: "type" | "text" | "keyword";
}

export interface IntelligenceProfile {
  name: string;
  commander: boolean;
  signals: IntelligenceSignal[];
  colors_produced?: string[];
  activation_speed?: IntelligenceActivationSpeed | null;
  summoning_sick_relevant?: boolean | null;
  back_face_signals?: IntelligenceSignal[];
  sacrifice_choices?: Array<{
    actor: "controller" | "each_opponent" | "target_opponent" | "each_player"
      | "target_player" | "any_player" | "each_other" | "opponents_only";
    timing: "cast" | "activate" | "kicker" | "resolution";
    kinds: Array<"artifact" | "creature" | "enchantment" | "land">;
    another: boolean;
    other_only_kinds?: Array<"artifact" | "creature" | "enchantment" | "land">;
    optional: boolean;
    prefix: string;
    evidence: string;
  }>;
  unparsed_sacrifices?: string[];
  conditions?: string[];
}

export interface IntelligenceStrategy {
  archetype: string;
  commanders: string[];
  direct_support: string[];
  support: string[];
  recipients: string[];
  edge_count: number;
  untruncated_edge_count?: number;
  truncated_link_count?: number;
}

export interface IntelligenceLinkQueryRequest {
  commanders: string[];
  mainboard: string[];
  card_name?: string | null;
  archetype?: string | null;
  offset?: number;
  limit?: number;
}

export interface IntelligenceLinkQueryResponse {
  total_matching_links: number;
  links: DeckIntelligence["links"];
  two_hop_chains: [string, string, string][];
  chains_truncated: boolean;
}

export interface DeckIntelligence {
  profiles: IntelligenceProfile[];
  strategies: IntelligenceStrategy[];
  links: Array<{ source: string; target: string; channel: string }>;
  total_links: number;
  skipped: string[];
}

export type CombosStatus = "ok" | "cached" | "unavailable" | "skipped";

export interface DeckAnalyzeResponse {
  intelligence?: DeckIntelligence | null;
  source_type: AnalyzeSourceType;
  sample_deck_id: string | null;
  source_url: string | null;
  deck_name: string | null;
  deck_hash: string;
  commanders: ResolvedDeckCard[];
  mainboard: ResolvedDeckCard[];
  ignored_cards: RawDeckEntry[];
  unresolved_cards: string[];
  legality: LegalityReport;
  combos: ComboLookupResponse;
  combo_warning: string | null;
  combos_status?: CombosStatus | null;
  engine_version?: string | null;
  formula_version?: string | null;
  lens_evaluation: DeckLensEvaluation;
  analysis: DeckAnalysisReport;
  simulation: SimulationReportPayload | null;
  simulation_warning: string | null;
}
