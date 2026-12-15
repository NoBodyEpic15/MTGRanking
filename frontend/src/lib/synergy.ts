import type {
  CardScoreBreakdown,
  DeckAnalyzeResponse,
  LensRoleClassification,
  ResolvedDeckCard,
} from "../types/api";
import {
  type IntelligenceLink,
  formatChannelLabel,
  getChannelArchetype,
} from "./intelligence.ts";

export interface SynergyNodeSummary {
  name: string;
  isCommander: boolean;
  isLand: boolean;
  providesCount: number;
  usesCount: number;
  incomingLinks: IntelligenceLink[];
  outgoingLinks: IntelligenceLink[];
  totalPreviewLinks: number;
  lensRole: LensRoleClassification | null;
  roles: string[];
  inConfirmedCombo: boolean;
  strategies: string[];
  isSkipped: boolean;
}

export interface MechanicalChain {
  first: string;
  bridge: string;
  third: string;
  firstChannel: string;
  secondChannel: string;
  involvesCommander: boolean;
}

export interface SynergyFilterState {
  selectedCard: string | null;
  archetype: string;
  channel: string;
  commanderOnly: boolean;
  searchQuery: string;
}

export interface SynergyIndex {
  nodes: SynergyNodeSummary[];
  nodeByLowerName: Map<string, SynergyNodeSummary>;
  availableArchetypes: string[];
  availableChannels: string[];
  commanderNames: Set<string>;
  isTruncated: boolean;
  shownLinks: number;
  totalLinks: number;
  skippedCards: string[];
  limitedSupportCards: SynergyNodeSummary[];
}

function normalizeName(name: string): string {
  return name.trim().toLowerCase();
}

function isPureLandCard(card: ResolvedDeckCard | undefined): boolean {
  if (!card) return false;
  const frontType = (card.card_faces[0]?.type_line ?? card.type_line.split(" // ")[0]).toLowerCase();
  return /\bland\b/.test(frontType);
}

export function buildSynergyIndex(data: DeckAnalyzeResponse): SynergyIndex {
  const intelligence = data.intelligence;
  const commanderNames = new Set<string>();
  const commanderLower = new Set<string>();

  for (const cmd of data.commanders) {
    const cname = cmd.name ?? cmd.input_name;
    commanderNames.add(cname);
    commanderLower.add(normalizeName(cname));
  }

  const cardByLower = new Map<string, ResolvedDeckCard>();
  for (const card of [...data.commanders, ...data.mainboard]) {
    const cname = card.name ?? card.input_name;
    cardByLower.set(normalizeName(cname), card);
    if (card.front_face_name) {
      cardByLower.set(normalizeName(card.front_face_name), card);
    }
  }

  const breakdownByLower = new Map<string, CardScoreBreakdown>();
  for (const bd of data.analysis.card_breakdowns) {
    breakdownByLower.set(normalizeName(bd.name), bd);
  }

  const comboPieceLower = new Set<string>();
  for (const entry of [
    ...data.combos.two_card_combos,
    ...data.combos.three_card_combos,
    ...data.combos.four_plus_card_combos,
  ]) {
    for (const piece of entry.pieces) {
      if (piece.is_in_deck) {
        comboPieceLower.add(normalizeName(piece.name));
      }
    }
  }

  const lensRoleByLower = new Map<string, LensRoleClassification>();
  for (const [cardName, adj] of Object.entries(data.lens_evaluation.card_adjustments)) {
    lensRoleByLower.set(normalizeName(cardName), adj.role_classification);
    lensRoleByLower.set(normalizeName(adj.card_name), adj.role_classification);
  }

  if (!intelligence) {
    return {
      nodes: [],
      nodeByLowerName: new Map(),
      availableArchetypes: [],
      availableChannels: [],
      commanderNames,
      isTruncated: false,
      shownLinks: 0,
      totalLinks: 0,
      skippedCards: [],
      limitedSupportCards: [],
    };
  }

  for (const prof of intelligence.profiles) {
    if (prof.commander) {
      commanderNames.add(prof.name);
      commanderLower.add(normalizeName(prof.name));
    }
  }

  const incomingByLower = new Map<string, IntelligenceLink[]>();
  const outgoingByLower = new Map<string, IntelligenceLink[]>();
  const channelSet = new Set<string>();

  for (const link of intelligence.links) {
    channelSet.add(link.channel);
    const sLower = normalizeName(link.source);
    const tLower = normalizeName(link.target);

    const outList = outgoingByLower.get(sLower);
    if (outList) outList.push(link);
    else outgoingByLower.set(sLower, [link]);

    const inList = incomingByLower.get(tLower);
    if (inList) inList.push(link);
    else incomingByLower.set(tLower, [link]);
  }

  const strategiesByLower = new Map<string, Set<string>>();
  const archetypeSet = new Set<string>();
  for (const strategy of intelligence.strategies) {
    archetypeSet.add(strategy.archetype);
    for (const member of [...strategy.commanders, ...strategy.support, ...strategy.recipients]) {
      const mLower = normalizeName(member);
      const set = strategiesByLower.get(mLower) ?? new Set<string>();
      set.add(strategy.archetype);
      strategiesByLower.set(mLower, set);
    }
  }
  for (const channel of channelSet) {
    archetypeSet.add(getChannelArchetype(channel));
  }

  const skippedLower = new Set(intelligence.skipped.map(normalizeName));
  const nodeByLowerName = new Map<string, SynergyNodeSummary>();
  const nodes: SynergyNodeSummary[] = [];

  for (const prof of intelligence.profiles) {
    const key = normalizeName(prof.name);
    const resolvedCard = cardByLower.get(key);
    const bd = breakdownByLower.get(key);
    const incoming = incomingByLower.get(key) ?? [];
    const outgoing = outgoingByLower.get(key) ?? [];
    const providesCount = prof.signals.filter((s) => s.direction === "provides").length;
    const usesCount = prof.signals.filter((s) => s.direction === "uses").length;

    const summary: SynergyNodeSummary = {
      name: prof.name,
      isCommander: prof.commander || commanderLower.has(key),
      isLand: isPureLandCard(resolvedCard),
      providesCount,
      usesCount,
      incomingLinks: incoming,
      outgoingLinks: outgoing,
      totalPreviewLinks: incoming.length + outgoing.length,
      lensRole: lensRoleByLower.get(key) ?? bd?.lens_role ?? null,
      roles: bd?.roles ?? [],
      inConfirmedCombo: comboPieceLower.has(key),
      strategies: Array.from(strategiesByLower.get(key) ?? []).sort(),
      isSkipped: skippedLower.has(key),
    };

    nodeByLowerName.set(key, summary);
    nodes.push(summary);
  }

  nodes.sort((a, b) => {
    if (a.isCommander !== b.isCommander) return a.isCommander ? -1 : 1;
    if (b.totalPreviewLinks !== a.totalPreviewLinks) {
      return b.totalPreviewLinks - a.totalPreviewLinks;
    }
    return a.name.localeCompare(b.name);
  });

  const limitedSupportCards = nodes
    .filter((node) => !node.isLand && node.totalPreviewLinks <= 1)
    .sort((a, b) => {
      if (a.isCommander !== b.isCommander) return a.isCommander ? -1 : 1;
      if (a.totalPreviewLinks !== b.totalPreviewLinks) {
        return a.totalPreviewLinks - b.totalPreviewLinks;
      }
      return a.name.localeCompare(b.name);
    });

  return {
    nodes,
    nodeByLowerName,
    availableArchetypes: Array.from(archetypeSet).sort(),
    availableChannels: Array.from(channelSet).sort(),
    commanderNames,
    isTruncated: intelligence.total_links > intelligence.links.length,
    shownLinks: intelligence.links.length,
    totalLinks: intelligence.total_links,
    skippedCards: [...intelligence.skipped],
    limitedSupportCards,
  };
}

export function filterSynergyLinks(
  links: IntelligenceLink[],
  index: SynergyIndex,
  filters: SynergyFilterState,
): IntelligenceLink[] {
  const commanderLower = new Set(Array.from(index.commanderNames).map(normalizeName));
  const selectedLower = filters.selectedCard ? normalizeName(filters.selectedCard) : null;
  const queryLower = filters.searchQuery.trim().toLowerCase();

  return links.filter((link) => {
    if (filters.archetype !== "all" && getChannelArchetype(link.channel) !== filters.archetype) {
      return false;
    }
    if (filters.channel !== "all" && link.channel !== filters.channel) {
      return false;
    }
    const sourceLower = normalizeName(link.source);
    const targetLower = normalizeName(link.target);

    if (
      filters.commanderOnly &&
      !commanderLower.has(sourceLower) &&
      !commanderLower.has(targetLower)
    ) {
      return false;
    }

    if (selectedLower && sourceLower !== selectedLower && targetLower !== selectedLower) {
      return false;
    }

    if (queryLower) {
      const channelLabel = formatChannelLabel(link.channel).toLowerCase();
      const matchesQuery =
        sourceLower.includes(queryLower) ||
        targetLower.includes(queryLower) ||
        link.channel.toLowerCase().includes(queryLower) ||
        channelLabel.includes(queryLower);
      if (!matchesQuery) return false;
    }

    return true;
  });
}

export function extractTwoHopChains(
  links: IntelligenceLink[],
  commanderNames: Set<string>,
  focusCard?: string | null,
  maxChains = 18,
): MechanicalChain[] {
  const commanderLower = new Set(Array.from(commanderNames).map(normalizeName));
  const focusLower = focusCard ? normalizeName(focusCard) : null;

  const outgoing = new Map<string, IntelligenceLink[]>();
  for (const link of links) {
    const key = normalizeName(link.source);
    const bucket = outgoing.get(key);
    if (bucket) bucket.push(link);
    else outgoing.set(key, [link]);
  }

  const seen = new Set<string>();
  const chains: MechanicalChain[] = [];

  for (const firstLink of links) {
    const first = firstLink.source;
    const bridge = firstLink.target;
    if (normalizeName(first) === normalizeName(bridge)) continue;

    const nextLinks = outgoing.get(normalizeName(bridge)) ?? [];
    for (const secondLink of nextLinks) {
      const third = secondLink.target;
      const tLower = normalizeName(third);
      if (tLower === normalizeName(first) || tLower === normalizeName(bridge)) continue;

      const dedupKey = `${first}|${bridge}|${third}|${firstLink.channel}|${secondLink.channel}`;
      if (seen.has(dedupKey)) continue;
      seen.add(dedupKey);

      const involvesCommander =
        commanderLower.has(normalizeName(first)) ||
        commanderLower.has(normalizeName(bridge)) ||
        commanderLower.has(tLower);

      chains.push({
        first,
        bridge,
        third,
        firstChannel: firstLink.channel,
        secondChannel: secondLink.channel,
        involvesCommander,
      });
    }
  }

  chains.sort((a, b) => {
    if (focusLower) {
      const aFocus =
        normalizeName(a.first) === focusLower ||
        normalizeName(a.bridge) === focusLower ||
        normalizeName(a.third) === focusLower;
      const bFocus =
        normalizeName(b.first) === focusLower ||
        normalizeName(b.bridge) === focusLower ||
        normalizeName(b.third) === focusLower;
      if (aFocus !== bFocus) return aFocus ? -1 : 1;
    }
    if (a.involvesCommander !== b.involvesCommander) {
      return a.involvesCommander ? -1 : 1;
    }
    return (
      a.first.localeCompare(b.first) ||
      a.bridge.localeCompare(b.bridge) ||
      a.third.localeCompare(b.third)
    );
  });

  return chains.slice(0, maxChains);
}
