import type { DeckIntelligence } from "../types/api";

export type IntelligenceProfile = DeckIntelligence["profiles"][number];
export type IntelligenceSignal = IntelligenceProfile["signals"][number];
export type IntelligenceStrategy = DeckIntelligence["strategies"][number];
export type IntelligenceLink = DeckIntelligence["links"][number];

export interface LinkEvidenceDetail {
  providerName: string;
  recipientName: string;
  channel: string;
  providerSignals: IntelligenceSignal[];
  recipientSignals: IntelligenceSignal[];
}

export interface CardStrategyMembership {
  strategy: IntelligenceStrategy;
  isAnchoredCommander: boolean;
  isDirectSupport: boolean;
  isSupport: boolean;
  isRecipient: boolean;
}

export interface CardIntelligenceSummary {
  hasIntelligencePayload: boolean;
  profile: IntelligenceProfile | null;
  providesSignals: IntelligenceSignal[];
  usesSignals: IntelligenceSignal[];
  strategiesSupported: CardStrategyMembership[];
  incomingLinks: IntelligenceLink[];
  outgoingLinks: IntelligenceLink[];
  isSkipped: boolean;
  linksTruncated: boolean;
  totalDeckLinks: number;
  shownDeckLinks: number;
}

const ARCHETYPE_LABELS: Record<string, string> = {
  animate_artifacts_enchantments: "Animate Artifacts & Enchantments",
  aristocrats: "Aristocrats / Sacrifice",
  artifacts: "Artifacts",
  auras: "Auras",
  big_colorless: "Big Colorless",
  blink: "Blink / Flicker",
  blitz: "Blitz (MV 4+ Creatures)",
  counters: "+1/+1 Counters",
  cycling: "Cycling",
  discard: "Discard",
  dungeons: "Dungeons & Venture",
  enchantments: "Enchantments",
  equipment: "Equipment",
  exile_cast: "Cast From Exile",
  extra_draw: "Extra Card Draw",
  graveyard: "Graveyard / Self-Mill",
  historic: "Historic Spells",
  landfall: "Lands & Landfall",
  legendary_creatures: "Legendary Matters",
  lifegain: "Lifegain",
  mill: "Mill",
  mutate: "Mutate",
  noncreature: "Noncreature Spells",
  outlaws: "Outlaws",
  party: "Full Party",
  planeswalkers: "Planeswalkers",
  polymorph: "Polymorph / Cheat Targets",
  spellslinger: "Spellslinger",
  tokens: "Tokens",
  vehicles: "Vehicles",
  x_spells: "X Spells",
};

const CHANNEL_LABELS: Record<string, string> = {
  animate_mv4_plus: "Animate Noncreature (MV 4+)",
  artifact: "Artifact",
  artifact_creature: "Artifact Creature",
  artifact_token: "Artifact Token",
  aura: "Aura",
  blink: "Blink / Leaves Battlefield",
  cheat_target: "High-MV Cheat Target",
  copy_spell: "Copy Spell",
  counter: "+1/+1 Counter",
  creature_mv4_plus: "Creature (MV 4+)",
  creature_token: "Creature Token",
  cycling: "Cycling",
  discard: "Discard",
  draw: "Extra Draw",
  enchantment: "Enchantment",
  enchantment_creature: "Enchantment Creature",
  equipment: "Equipment",
  exile_cast: "Cast From Exile",
  extra_land: "Extra Land Play / Landfall",
  graveyard_return: "Leaves Graveyard",
  historic_3: "Historic (MV 3+)",
  instant: "Instant",
  large_colorless: "Large Colorless",
  legendary_creature: "Legendary Creature",
  life_gain: "Gain Life",
  mill_event: "Mill",
  mutate: "Mutate",
  non_aura_enchantment: "Non-Aura Enchantment",
  noncreature: "Noncreature Spell",
  noncreature_artifact: "Noncreature Artifact",
  outlaw: "Outlaw",
  party_member: "Party Member",
  planeswalker: "Planeswalker",
  sacrifice_artifact: "Sacrifice Artifact",
  sacrifice_creature: "Sacrifice Creature",
  self_mill: "Self-Mill / Creature in Graveyard",
  sorcery: "Sorcery",
  token: "Token",
  vehicle: "Vehicle",
  venture: "Venture / Initiative",
  x_spell: "X Spell",
};

const CHANNEL_TO_ARCHETYPE: Record<string, string> = {
  animate_mv4_plus: "animate_artifacts_enchantments",
  artifact: "artifacts",
  artifact_creature: "artifacts",
  artifact_token: "artifacts",
  aura: "auras",
  blink: "blink",
  cheat_target: "polymorph",
  copy_spell: "spellslinger",
  counter: "counters",
  creature_mv4_plus: "blitz",
  creature_token: "tokens",
  cycling: "cycling",
  discard: "discard",
  draw: "extra_draw",
  enchantment: "enchantments",
  enchantment_creature: "enchantments",
  equipment: "equipment",
  exile_cast: "exile_cast",
  extra_land: "landfall",
  graveyard_return: "graveyard",
  historic_3: "historic",
  instant: "spellslinger",
  large_colorless: "big_colorless",
  legendary_creature: "legendary_creatures",
  life_gain: "lifegain",
  mill_event: "mill",
  mutate: "mutate",
  non_aura_enchantment: "enchantments",
  noncreature: "noncreature",
  noncreature_artifact: "artifacts",
  outlaw: "outlaws",
  party_member: "party",
  planeswalker: "planeswalkers",
  sacrifice_artifact: "artifacts",
  sacrifice_creature: "aristocrats",
  self_mill: "graveyard",
  sorcery: "spellslinger",
  token: "tokens",
  vehicle: "vehicles",
  venture: "dungeons",
  x_spell: "x_spells",
};

function titleCaseWords(raw: string): string {
  return raw
    .split(/[_-]+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export function formatArchetypeLabel(archetype: string): string {
  const trimmed = archetype.trim();
  if (!trimmed) return "Unknown Theme";
  const mapped = ARCHETYPE_LABELS[trimmed];
  if (mapped) return mapped;
  if (trimmed.includes(":")) {
    const [prefix, ...rest] = trimmed.split(":");
    return `${titleCaseWords(prefix)}: ${titleCaseWords(rest.join(":"))}`;
  }
  return titleCaseWords(trimmed);
}

export function formatChannelLabel(channel: string): string {
  const trimmed = channel.trim();
  if (!trimmed) return "Unknown Channel";
  const mapped = CHANNEL_LABELS[trimmed];
  if (mapped) return mapped;
  if (trimmed.includes(":")) {
    const [prefix, ...rest] = trimmed.split(":");
    return `${titleCaseWords(prefix)}: ${titleCaseWords(rest.join(":"))}`;
  }
  return titleCaseWords(trimmed);
}

export function getChannelArchetype(channel: string): string {
  return CHANNEL_TO_ARCHETYPE[channel] ?? channel;
}

export function splitStrategies(intelligence: DeckIntelligence): {
  commanderThemes: IntelligenceStrategy[];
  otherThemes: IntelligenceStrategy[];
} {
  const commanderThemes: IntelligenceStrategy[] = [];
  const otherThemes: IntelligenceStrategy[] = [];
  for (const strategy of intelligence.strategies) {
    if (strategy.commanders.length > 0) {
      commanderThemes.push(strategy);
    } else {
      otherThemes.push(strategy);
    }
  }
  return { commanderThemes, otherThemes };
}

function buildNameCandidates(cardName: string, frontFaceName?: string | null): Set<string> {
  const set = new Set<string>();
  const primary = cardName.trim().toLowerCase();
  if (primary) set.add(primary);
  if (primary.includes(" // ")) {
    const front = primary.split(" // ")[0].trim();
    if (front) set.add(front);
  }
  const frontProp = frontFaceName?.trim().toLowerCase();
  if (frontProp) set.add(frontProp);
  return set;
}

function matchesNameSet(candidate: string, names: Set<string>): boolean {
  const lower = candidate.trim().toLowerCase();
  if (names.has(lower)) return true;
  if (lower.includes(" // ")) {
    return names.has(lower.split(" // ")[0].trim());
  }
  return false;
}

export function getLinkEvidence(
  intelligence: DeckIntelligence,
  link: IntelligenceLink,
): LinkEvidenceDetail {
  const sourceLower = link.source.trim().toLowerCase();
  const targetLower = link.target.trim().toLowerCase();

  const sourceProfile = intelligence.profiles.find(
    (p) => p.name.trim().toLowerCase() === sourceLower,
  );
  const targetProfile = intelligence.profiles.find(
    (p) => p.name.trim().toLowerCase() === targetLower,
  );

  const providerSignals = (sourceProfile?.signals ?? []).filter(
    (sig) => sig.direction === "provides" && sig.channel === link.channel,
  );
  const recipientSignals = (targetProfile?.signals ?? []).filter(
    (sig) => sig.direction === "uses" && sig.channel === link.channel,
  );

  return {
    providerName: sourceProfile?.name ?? link.source,
    recipientName: targetProfile?.name ?? link.target,
    channel: link.channel,
    providerSignals,
    recipientSignals,
  };
}

export function getCardIntelligenceSummary(
  intelligence: DeckIntelligence | null | undefined,
  cardName: string,
  frontFaceName?: string | null,
): CardIntelligenceSummary {
  if (!intelligence) {
    return {
      hasIntelligencePayload: false,
      profile: null,
      providesSignals: [],
      usesSignals: [],
      strategiesSupported: [],
      incomingLinks: [],
      outgoingLinks: [],
      isSkipped: false,
      linksTruncated: false,
      totalDeckLinks: 0,
      shownDeckLinks: 0,
    };
  }

  const names = buildNameCandidates(cardName, frontFaceName);
  const profile =
    intelligence.profiles.find((p) => matchesNameSet(p.name, names)) ?? null;

  const profileNames = profile ? buildNameCandidates(profile.name, frontFaceName) : names;

  const providesSignals = (profile?.signals ?? []).filter((s) => s.direction === "provides");
  const usesSignals = (profile?.signals ?? []).filter((s) => s.direction === "uses");

  const strategiesSupported: CardStrategyMembership[] = [];
  for (const strategy of intelligence.strategies) {
    const isAnchoredCommander = strategy.commanders.some((n) => matchesNameSet(n, profileNames));
    const isDirectSupport = strategy.direct_support.some((n) => matchesNameSet(n, profileNames));
    const isSupport = strategy.support.some((n) => matchesNameSet(n, profileNames));
    const isRecipient = strategy.recipients.some((n) => matchesNameSet(n, profileNames));
    if (isAnchoredCommander || isDirectSupport || isSupport || isRecipient) {
      strategiesSupported.push({
        strategy,
        isAnchoredCommander,
        isDirectSupport,
        isSupport,
        isRecipient,
      });
    }
  }

  const incomingLinks = intelligence.links.filter((link) =>
    matchesNameSet(link.target, profileNames),
  );
  const outgoingLinks = intelligence.links.filter((link) =>
    matchesNameSet(link.source, profileNames),
  );
  const isSkipped = intelligence.skipped.some((n) => matchesNameSet(n, names));

  return {
    hasIntelligencePayload: true,
    profile,
    providesSignals,
    usesSignals,
    strategiesSupported,
    incomingLinks,
    outgoingLinks,
    isSkipped,
    linksTruncated: intelligence.total_links > intelligence.links.length,
    totalDeckLinks: intelligence.total_links,
    shownDeckLinks: intelligence.links.length,
  };
}
