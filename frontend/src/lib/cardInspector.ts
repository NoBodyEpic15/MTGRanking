import type {
  BracketTrigger,
  CardLensAdjustment,
  CardScoreBreakdown,
  ComboEntry,
  DeckAnalyzeResponse,
  GameChangerMatch,
  ImprovementSuggestion,
  IntelligenceActivationSpeed,
  IntelligenceProfile,
  IntelligenceSignal,
  ResolvedDeckCard,
} from "../types/api";
import { type CardIntelligenceSummary, getCardIntelligenceSummary } from "./intelligence.ts";

export interface CardComboMatch {
  bucket: "2" | "3" | "4+" | "near";
  entry: ComboEntry;
}

export type IntelligenceSacrificeChoice = NonNullable<
  IntelligenceProfile["sacrifice_choices"]
>[number];

export interface SacrificeActorDescription {
  label: string;
  badgeClass: string;
  explanation: string;
  isControllerLinkEligible: boolean;
}

export function describeSacrificeActor(
  actor: IntelligenceSacrificeChoice["actor"],
): SacrificeActorDescription {
  switch (actor) {
    case "controller":
      return {
        label: "Controller",
        badgeClass: "border-emerald-500/40 bg-emerald-500/10 text-emerald-300",
        explanation: "Explicit controller sacrifice — eligible for sacrifice synergy links.",
        isControllerLinkEligible: true,
      };
    case "opponents_only":
      return {
        label: "Opponents Only",
        badgeClass: "border-rose-500/40 bg-rose-500/10 text-rose-200",
        explanation:
          "Only opponents may activate — never attributed to controller or synergy links.",
        isControllerLinkEligible: false,
      };
    case "any_player":
      return {
        label: "Any Player (Shared)",
        badgeClass: "border-amber-500/40 bg-amber-500/10 text-amber-200",
        explanation:
          "Shared table ability — visible here, excluded from automatic controller synergy links.",
        isControllerLinkEligible: false,
      };
    case "each_player":
      return {
        label: "Each Player",
        badgeClass: "border-amber-500/40 bg-amber-500/10 text-amber-200",
        explanation:
          "Symmetrical table sacrifice — excluded from automatic controller synergy links.",
        isControllerLinkEligible: false,
      };
    case "target_player":
      return {
        label: "Target Player",
        badgeClass: "border-amber-500/40 bg-amber-500/10 text-amber-200",
        explanation:
          "Target-player sacrifice (typically removal) — excluded from automatic controller synergy links.",
        isControllerLinkEligible: false,
      };
    case "each_opponent":
      return {
        label: "Each Opponent",
        badgeClass: "border-amber-500/40 bg-amber-500/10 text-amber-200",
        explanation: "Opponent-focused sacrifice — excluded from controller synergy links.",
        isControllerLinkEligible: false,
      };
    case "target_opponent":
      return {
        label: "Target Opponent",
        badgeClass: "border-amber-500/40 bg-amber-500/10 text-amber-200",
        explanation: "Opponent-focused sacrifice — excluded from controller synergy links.",
        isControllerLinkEligible: false,
      };
    case "each_other":
      return {
        label: "Each Other Player",
        badgeClass: "border-amber-500/40 bg-amber-500/10 text-amber-200",
        explanation: "Opponent-focused sacrifice — excluded from controller synergy links.",
        isControllerLinkEligible: false,
      };
  }
}

export interface CardV3Attributes {
  colorsProduced: string[];
  activationSpeed: IntelligenceActivationSpeed | null;
  summoningSickRelevant: boolean | null;
  backFaceSignals: IntelligenceSignal[];
  sacrificeChoices: IntelligenceSacrificeChoice[];
  unparsedSacrifices: string[];
  conditions: string[];
}

export interface CardInspectorData {
  requestedName: string;
  displayName: string;
  card: ResolvedDeckCard | null;
  breakdown: CardScoreBreakdown | null;
  lensAdjustment: CardLensAdjustment | null;
  intelligenceSummary: CardIntelligenceSummary;
  combos: CardComboMatch[];
  gameChanger: GameChangerMatch | null;
  bracketTriggers: BracketTrigger[];
  relatedImprovements: ImprovementSuggestion[];
  /** Structured R4 attributes extracted when Card Intelligence V3+ fields are present. */
  v3Attributes?: CardV3Attributes | null;
  /** Extension slot reserved for future unmodeled Card Intelligence V3+ attributes. */
  futureV3Metadata?: Record<string, unknown> | null;
}

function normalizeLookupName(name: string): string {
  return name.trim().toLowerCase();
}

function cardNameVariants(
  cardName: string,
  frontFaceName?: string | null,
  inputName?: string | null,
): Set<string> {
  const variants = new Set<string>();
  for (const candidate of [cardName, frontFaceName, inputName]) {
    if (!candidate) continue;
    const lower = normalizeLookupName(candidate);
    if (!lower) continue;
    variants.add(lower);
    if (lower.includes(" // ")) {
      variants.add(lower.split(" // ")[0].trim());
    }
  }
  return variants;
}

function matchesAnyVariant(candidate: string | null | undefined, variants: Set<string>): boolean {
  if (!candidate) return false;
  const lower = normalizeLookupName(candidate);
  if (variants.has(lower)) return true;
  if (lower.includes(" // ")) {
    return variants.has(lower.split(" // ")[0].trim());
  }
  return false;
}

export function buildCardInspectorData(
  data: DeckAnalyzeResponse,
  requestedName: string,
): CardInspectorData {
  const allCards = [...data.commanders, ...data.mainboard];
  const initialVariants = cardNameVariants(requestedName);

  const card =
    allCards.find((entry) =>
      cardNameVariants(
        entry.name ?? entry.input_name,
        entry.front_face_name,
        entry.input_name,
      ).has(normalizeLookupName(requestedName)) ||
      matchesAnyVariant(entry.name, initialVariants) ||
      matchesAnyVariant(entry.front_face_name, initialVariants) ||
      matchesAnyVariant(entry.input_name, initialVariants),
    ) ?? null;

  const displayName = card?.name ?? card?.input_name ?? requestedName;
  const variants = cardNameVariants(
    displayName,
    card?.front_face_name,
    card?.input_name ?? requestedName,
  );

  const breakdown =
    data.analysis.card_breakdowns.find((item) => matchesAnyVariant(item.name, variants)) ?? null;

  let lensAdjustment: CardLensAdjustment | null =
    data.lens_evaluation.card_adjustments[displayName] ??
    data.lens_evaluation.card_adjustments[requestedName] ??
    null;
  if (!lensAdjustment) {
    for (const [key, value] of Object.entries(data.lens_evaluation.card_adjustments)) {
      if (matchesAnyVariant(key, variants) || matchesAnyVariant(value.card_name, variants)) {
        lensAdjustment = value;
        break;
      }
    }
  }

  const intelligenceSummary = getCardIntelligenceSummary(
    data.intelligence,
    displayName,
    card?.front_face_name,
  );

  const combos: CardComboMatch[] = [];
  const buckets: Array<{ bucket: CardComboMatch["bucket"]; list: ComboEntry[] }> = [
    { bucket: "2", list: data.combos.two_card_combos },
    { bucket: "3", list: data.combos.three_card_combos },
    { bucket: "4+", list: data.combos.four_plus_card_combos },
    { bucket: "near", list: data.combos.near_combos },
  ];
  for (const { bucket, list } of buckets) {
    for (const entry of list) {
      if (entry.pieces.some((piece) => matchesAnyVariant(piece.name, variants))) {
        combos.push({ bucket, entry });
      }
    }
  }

  const gameChanger =
    data.analysis.official_bracket.game_changers.find((gc) =>
      matchesAnyVariant(gc.name, variants),
    ) ?? null;

  const bracketTriggers = data.analysis.official_bracket.reasons.filter((reason) =>
    reason.cards.some((cardInTrigger) => matchesAnyVariant(cardInTrigger, variants)),
  );

  const relatedImprovements = data.analysis.improvements.filter((imp) =>
    imp.target_cards.some((target) => matchesAnyVariant(target, variants)),
  );

  const profile = intelligenceSummary.profile;
  const colorsProduced = profile?.colors_produced ?? [];
  const activationSpeed = profile?.activation_speed ?? null;
  const summoningSickRelevant =
    typeof profile?.summoning_sick_relevant === "boolean"
      ? profile.summoning_sick_relevant
      : null;
  const backFaceSignals = profile?.back_face_signals ?? [];
  const sacrificeChoices = profile?.sacrifice_choices ?? [];
  const unparsedSacrifices = profile?.unparsed_sacrifices ?? [];
  const conditions = profile?.conditions ?? [];
  const hasV3Attributes =
    colorsProduced.length > 0 ||
    activationSpeed !== null ||
    summoningSickRelevant !== null ||
    backFaceSignals.length > 0 ||
    sacrificeChoices.length > 0 ||
    unparsedSacrifices.length > 0 ||
    conditions.length > 0;

  return {
    requestedName,
    displayName,
    card,
    breakdown,
    lensAdjustment,
    intelligenceSummary,
    combos,
    gameChanger,
    bracketTriggers,
    relatedImprovements,
    v3Attributes: hasV3Attributes
      ? {
          colorsProduced,
          activationSpeed,
          summoningSickRelevant,
          backFaceSignals,
          sacrificeChoices,
          unparsedSacrifices,
          conditions,
        }
      : null,
    futureV3Metadata: null,
  };
}
