export type SectionName = "commander" | "mainboard" | "sideboard" | "maybeboard";
export type SourceType = "text" | "archidekt" | "moxfield";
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
  colors: string[];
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
