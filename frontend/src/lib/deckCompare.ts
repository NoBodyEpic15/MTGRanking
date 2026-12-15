import type {
  ColorFixingMetric,
  ComboEntry,
  CombosStatus,
  DeckAnalyzeResponse,
  EventCurveSummary,
  EventTurnMetric,
  PillarKey,
  ResolvedDeckCard,
  SimulationReportPayload,
} from "../types/api.ts";

export interface ComparisonSideInput {
  label: string;
  engineVersion: string | null;
  formulaVersion?: string | null;
  data: DeckAnalyzeResponse;
}

export interface CardDiffItem {
  name: string;
  quantityA: number;
  quantityB: number;
  deltaQuantity: number;
  section: "commander" | "mainboard";
  rawCmc: number;
  typeLine: string;
}

export interface PillarDeltaItem {
  key: PillarKey;
  label: string;
  scoreA: number;
  scoreB: number;
  delta: number;
}

export interface ManaCurveOverlayBucket {
  cmc_label: string;
  rawA: number;
  rawB: number;
  effA: number;
  effB: number;
}

export interface ColorFixingDeltaItem {
  color: string;
  metricA: ColorFixingMetric | null;
  metricB: ColorFixingMetric | null;
}

export interface StrategyDeltaItem {
  archetype: string;
  status: "shared" | "gained" | "lost";
  commanderAnchoredA: boolean;
  commanderAnchoredB: boolean;
  directSupportA: number;
  directSupportB: number;
  supportA: number;
  supportB: number;
  edgeCountA: number;
  edgeCountB: number;
}

export interface SimulationMetricRow {
  key: string;
  label: string;
  format: "rate" | "turn" | "mana" | "count";
  valueA: number | null;
  valueB: number | null;
  delta: number | null;
  noteA?: string;
  noteB?: string;
}

export interface SimulationTurnCompareRow {
  turn: number;
  avgA: number | null;
  avgB: number | null;
}

export interface EventCheckpointComparison {
  eventKey: "commander" | "payoff";
  eventLabel: string;
  turn: number;
  metricA: EventTurnMetric | null;
  metricB: EventTurnMetric | null;
  delta: number | null;
  intervalsOverlap: boolean | null;
  interpretationNote: string;
}

export interface TradeOffHighlight {
  id: string;
  tone: "tradeoff" | "gain" | "caution";
  headline: string;
  detail: string;
}

export interface DeckComparisonReport {
  sideA: ComparisonSideInput;
  sideB: ComparisonSideInput;
  engineVersionMismatch: boolean;
  formulaVersionMismatch: boolean;
  commandersChanged: boolean;
  commandersAdded: CardDiffItem[];
  commandersRemoved: CardDiffItem[];
  cardsAdded: CardDiffItem[];
  cardsRemoved: CardDiffItem[];
  unchangedMainboardCopies: number;
  powerA: number;
  powerB: number;
  powerDelta: number;
  deckbuildingA: number;
  deckbuildingB: number;
  deckbuildingDelta: number;
  officialBracketA: number;
  officialBracketB: number;
  effectiveBracketA: number;
  effectiveBracketB: number;
  gameChangersAdded: string[];
  gameChangersRemoved: string[];
  fastManaDelta: number;
  pillars: PillarDeltaItem[];
  totalLandsA: number;
  totalLandsB: number;
  untappedRatioA: number;
  untappedRatioB: number;
  rawAvgCmcA: number;
  rawAvgCmcB: number;
  effectiveAvgCmcA: number;
  effectiveAvgCmcB: number;
  manaCurveOverlay: ManaCurveOverlayBucket[];
  colorFixing: ColorFixingDeltaItem[];
  strategies: StrategyDeltaItem[];
  intelligenceSummary: {
    hasA: boolean;
    hasB: boolean;
    totalLinksA: number | null;
    totalLinksB: number | null;
    truncatedA: boolean;
    truncatedB: boolean;
  };
  lensChanges: {
    activeLensesA: string[];
    activeLensesB: string[];
    enablersAdded: string[];
    enablersRemoved: string[];
    payoffsAdded: string[];
    payoffsRemoved: string[];
    antiSynergiesAdded: string[];
    antiSynergiesRemoved: string[];
  };
  combos: {
    warningA: string | null;
    warningB: string | null;
    statusA: CombosStatus | null;
    statusB: CombosStatus | null;
    unavailableA: boolean;
    unavailableB: boolean;
    exactTotalA: number;
    exactTotalB: number;
    twoCardDelta: number;
    threeCardDelta: number;
    fourPlusDelta: number;
    nearDelta: number;
    addedExact: ComboEntry[];
    removedExact: ComboEntry[];
  };
  simulation: {
    hasA: boolean;
    hasB: boolean;
    iterationsA: number | null;
    iterationsB: number | null;
    metricRows: SimulationMetricRow[];
    turnOverlay: SimulationTurnCompareRow[];
    eventComparisons: EventCheckpointComparison[];
    hasConfidenceIntervals: boolean;
    smallDifferenceNoiseRisk: boolean;
  };
  tradeOffs: TradeOffHighlight[];
}

function buildSectionMap(cards: ResolvedDeckCard[]): Map<string, ResolvedDeckCard & { displayName: string }> {
  const map = new Map<string, ResolvedDeckCard & { displayName: string }>();
  for (const card of cards) {
    const displayName = (card.name ?? card.input_name).trim();
    const key = displayName.toLowerCase();
    const existing = map.get(key);
    if (existing) {
      map.set(key, { ...existing, quantity: existing.quantity + card.quantity });
    } else {
      map.set(key, { ...card, displayName });
    }
  }
  return map;
}

function diffSectionCards(
  cardsA: ResolvedDeckCard[],
  cardsB: ResolvedDeckCard[],
  section: "commander" | "mainboard",
): {
  added: CardDiffItem[];
  removed: CardDiffItem[];
  unchangedCopies: number;
} {
  const mapA = buildSectionMap(cardsA);
  const mapB = buildSectionMap(cardsB);
  const allKeys = Array.from(new Set([...mapA.keys(), ...mapB.keys()])).sort();
  const added: CardDiffItem[] = [];
  const removed: CardDiffItem[] = [];
  let unchangedCopies = 0;

  for (const key of allKeys) {
    const cardA = mapA.get(key);
    const cardB = mapB.get(key);
    const qtyA = cardA?.quantity ?? 0;
    const qtyB = cardB?.quantity ?? 0;
    unchangedCopies += Math.min(qtyA, qtyB);

    if (qtyB > qtyA && cardB) {
      added.push({
        name: cardB.displayName,
        quantityA: qtyA,
        quantityB: qtyB,
        deltaQuantity: qtyB - qtyA,
        section,
        rawCmc: cardB.cmc,
        typeLine: cardB.type_line,
      });
    } else if (qtyA > qtyB && cardA) {
      removed.push({
        name: cardA.displayName,
        quantityA: qtyA,
        quantityB: qtyB,
        deltaQuantity: qtyA - qtyB,
        section,
        rawCmc: cardA.cmc,
        typeLine: cardA.type_line,
      });
    }
  }

  added.sort((a, b) => a.name.localeCompare(b.name));
  removed.sort((a, b) => a.name.localeCompare(b.name));

  return { added, removed, unchangedCopies };
}

function setDiff(listA: string[], listB: string[]): { added: string[]; removed: string[] } {
  const mapA = new Map(listA.map((item) => [item.toLowerCase(), item]));
  const mapB = new Map(listB.map((item) => [item.toLowerCase(), item]));
  const added: string[] = [];
  const removed: string[] = [];
  for (const [k, label] of mapB.entries()) {
    if (!mapA.has(k)) added.push(label);
  }
  for (const [k, label] of mapA.entries()) {
    if (!mapB.has(k)) removed.push(label);
  }
  added.sort((a, b) => a.localeCompare(b));
  removed.sort((a, b) => a.localeCompare(b));
  return { added, removed };
}

function getExactCombos(data: DeckAnalyzeResponse): ComboEntry[] {
  return [
    ...data.combos.two_card_combos,
    ...data.combos.three_card_combos,
    ...data.combos.four_plus_card_combos,
  ];
}

function buildSimulationMetricRows(
  simA: SimulationReportPayload | null,
  simB: SimulationReportPayload | null,
): { rows: SimulationMetricRow[]; smallDifferenceNoiseRisk: boolean } {
  const makeRow = (
    key: string,
    label: string,
    format: SimulationMetricRow["format"],
    valA: number | null,
    valB: number | null,
    noteA?: string,
    noteB?: string,
  ): SimulationMetricRow => ({
    key,
    label,
    format,
    valueA: valA,
    valueB: valB,
    delta: valA !== null && valB !== null ? valB - valA : null,
    noteA,
    noteB,
  });

  const payoffRateA = simA ? simA.lens_payoff_rate : null;
  const payoffRateB = simB ? simB.lens_payoff_rate : null;

  const rows: SimulationMetricRow[] = [
    makeRow(
      "iterations",
      "Simulation Sample Size",
      "count",
      simA ? simA.iterations : null,
      simB ? simB.iterations : null,
    ),
    makeRow(
      "keepable_hand_rate",
      "Opening 7 Keepable Rate",
      "rate",
      simA ? simA.keepable_hand_rate : null,
      simB ? simB.keepable_hand_rate : null,
    ),
    makeRow(
      "mana_screw_rate",
      "Mana Screw (<3 Lands by T5)",
      "rate",
      simA ? simA.mana_screw_rate : null,
      simB ? simB.mana_screw_rate : null,
    ),
    makeRow(
      "mana_flood_rate",
      "Mana Flood (7+ Lands by T5)",
      "rate",
      simA ? simA.mana_flood_rate : null,
      simB ? simB.mana_flood_rate : null,
    ),
    makeRow("avg_mana_t2", "Turn 2 Mean Mana", "mana", simA?.avg_mana_t2 ?? null, simB?.avg_mana_t2 ?? null),
    makeRow("avg_mana_t3", "Turn 3 Mean Mana", "mana", simA?.avg_mana_t3 ?? null, simB?.avg_mana_t3 ?? null),
    makeRow("avg_mana_t4", "Turn 4 Mean Mana", "mana", simA?.avg_mana_t4 ?? null, simB?.avg_mana_t4 ?? null),
    makeRow("avg_mana_t5", "Turn 5 Mean Mana", "mana", simA?.avg_mana_t5 ?? null, simB?.avg_mana_t5 ?? null),
    makeRow(
      "commander_cast_rate",
      "Commander Reached (Sim Window)",
      "rate",
      simA?.commander_cast_rate ?? null,
      simB?.commander_cast_rate ?? null,
    ),
    makeRow(
      "avg_commander_cast_turn",
      "Avg Commander Cast Turn",
      "turn",
      simA?.avg_commander_cast_turn ?? null,
      simB?.avg_commander_cast_turn ?? null,
    ),
    makeRow(
      "lens_payoff_rate",
      "Lens Payoff Reached (Sim Window)",
      "rate",
      payoffRateA,
      payoffRateB,
      simA && payoffRateA === null ? "Unavailable (no modeled payoff)" : undefined,
      simB && payoffRateB === null ? "Unavailable (no modeled payoff)" : undefined,
    ),
    makeRow(
      "avg_lens_payoff_turn",
      "Avg Lens Payoff Turn",
      "turn",
      simA?.avg_lens_payoff_turn ?? null,
      simB?.avg_lens_payoff_turn ?? null,
    ),
  ];

  const smallRateDiffs = rows.some(
    (r) =>
      r.format === "rate" &&
      r.delta !== null &&
      Math.abs(r.delta) > 0 &&
      Math.abs(r.delta) < 0.03,
  );
  const smallManaDiffs = rows.some(
    (r) =>
      (r.format === "mana" || r.format === "turn") &&
      r.delta !== null &&
      Math.abs(r.delta) > 0 &&
      Math.abs(r.delta) < 0.15,
  );

  return {
    rows,
    smallDifferenceNoiseRisk: Boolean(simA && simB && (smallRateDiffs || smallManaDiffs)),
  };
}

export function resolveComboLookupUnavailable(data: DeckAnalyzeResponse): boolean {
  return data.combos_status === "unavailable" || Boolean(data.combo_warning);
}

export function compareEventCheckpoints(
  eventKey: "commander" | "payoff",
  eventLabel: string,
  curveA?: EventCurveSummary | null,
  curveB?: EventCurveSummary | null,
): EventCheckpointComparison[] {
  const mapA = new Map<number, EventTurnMetric>(
    (curveA?.checkpoints ?? []).map((cp) => [cp.turn, cp]),
  );
  const mapB = new Map<number, EventTurnMetric>(
    (curveB?.checkpoints ?? []).map((cp) => [cp.turn, cp]),
  );
  const turns = Array.from(new Set([...mapA.keys(), ...mapB.keys()])).sort((a, b) => a - b);

  return turns.map((turn) => {
    const metricA = mapA.get(turn) ?? null;
    const metricB = mapB.get(turn) ?? null;
    if (metricA && metricB) {
      const delta = metricB.rate - metricA.rate;
      const intervalsOverlap =
        Math.max(metricA.ci_low, metricB.ci_low) <= Math.min(metricA.ci_high, metricB.ci_high);
      return {
        eventKey,
        eventLabel,
        turn,
        metricA,
        metricB,
        delta,
        intervalsOverlap,
        interpretationNote: intervalsOverlap
          ? "95% Wilson CIs overlap — difference may reflect Monte Carlo sampling variance."
          : "95% Wilson CIs are disjoint — statistically separated under Goldfish assumptions.",
      };
    }

    return {
      eventKey,
      eventLabel,
      turn,
      metricA,
      metricB,
      delta: null,
      intervalsOverlap: null,
      interpretationNote: "Single-sided EventCurve checkpoint — missing on comparator side.",
    };
  });
}

function buildTradeOffHighlights(params: {
  labelA: string;
  labelB: string;
  powerDelta: number;
  deckbuildingDelta: number;
  officialBracketA: number;
  officialBracketB: number;
  effectiveAvgCmcDelta: number;
  pillars: PillarDeltaItem[];
  combosTwoDelta: number;
  simA: SimulationReportPayload | null;
  simB: SimulationReportPayload | null;
  antiSynergiesAdded: string[];
  antiSynergiesRemoved: string[];
}): TradeOffHighlight[] {
  const highlights: TradeOffHighlight[] = [];
  const pillarMap = new Map(params.pillars.map((p) => [p.key, p]));
  const speed = pillarMap.get("effective_speed");
  const interaction = pillarMap.get("interaction_resilience");
  const manaBase = pillarMap.get("mana_base_consistency");
  const synergy = pillarMap.get("synergy");
  const wincons = pillarMap.get("wincons_combos");

  // Speed vs resilience / consistency trade-offs
  if (speed && interaction && speed.delta >= 0.25 && interaction.delta <= -0.25) {
    highlights.push({
      id: "speed-vs-interaction",
      tone: "tradeoff",
      headline: `${params.labelB} accelerates Effective Speed (+${speed.delta.toFixed(2)}) while trading away Interaction (${interaction.delta.toFixed(2)})`,
      detail:
        "Faster mana development or lower curve comes with thinner stack interaction/removal coverage against four-player tables.",
    });
  } else if (speed && interaction && speed.delta <= -0.25 && interaction.delta >= 0.25) {
    highlights.push({
      id: "interaction-vs-speed",
      tone: "tradeoff",
      headline: `${params.labelB} reinforces Interaction (+${interaction.delta.toFixed(2)}) at the cost of Effective Speed (${speed.delta.toFixed(2)})`,
      detail:
        "Additional reactive answers increase table resilience while modestly slowing proactive deployment.",
    });
  }

  if (speed && manaBase && speed.delta >= 0.25 && manaBase.delta <= -0.25) {
    highlights.push({
      id: "speed-vs-manabase",
      tone: "tradeoff",
      headline: `Higher Velocity (+${speed.delta.toFixed(2)} Speed) paired with Tighter Mana Base (${manaBase.delta.toFixed(2)})`,
      detail:
        "Check hypergeometric pip counts, total land count, and untapped land ratio before trusting faster raw velocity.",
    });
  }

  // Bracket compliance vs power/efficiency
  if (params.officialBracketB > params.officialBracketA) {
    highlights.push({
      id: "bracket-escalation",
      tone: "caution",
      headline: `Official WotC Bracket rises from B${params.officialBracketA} to B${params.officialBracketB}`,
      detail:
        "Added Game Changers, permanent fast mana, or 2-card combos qualify the build for higher-bracket pods.",
    });
  } else if (params.officialBracketB < params.officialBracketA) {
    highlights.push({
      id: "bracket-reduction",
      tone: "gain",
      headline: `Official WotC Bracket drops from B${params.officialBracketA} to B${params.officialBracketB}`,
      detail:
        "Removing bracket triggers opens access to lower-bracket pods under December 2026 rules.",
    });
  }

  // Curve shift vs wincon/synergy
  if (Math.abs(params.effectiveAvgCmcDelta) >= 0.15) {
    const dir = params.effectiveAvgCmcDelta < 0 ? "lowers" : "raises";
    const sign = params.effectiveAvgCmcDelta > 0 ? "+" : "";
    highlights.push({
      id: "ecmc-shift",
      tone: params.effectiveAvgCmcDelta < 0 ? "gain" : "tradeoff",
      headline: `Effective Average CMC ${dir} by ${sign}${params.effectiveAvgCmcDelta.toFixed(2)} eCMC`,
      detail:
        synergy && Math.abs(synergy.delta) >= 0.2
          ? `Alongside a ${synergy.delta > 0 ? "+" : ""}${synergy.delta.toFixed(2)} shift in Commander Synergy.`
          : "Reflects lens-weighted deployment cost changes across nonland spells.",
    });
  }

  // Combo lethality shift
  if (params.combosTwoDelta !== 0 || (wincons && Math.abs(wincons.delta) >= 0.35)) {
    highlights.push({
      id: "combo-shift",
      tone: "tradeoff",
      headline: `Wincons & Combos ${wincons ? (wincons.delta >= 0 ? `+${wincons.delta.toFixed(2)}` : wincons.delta.toFixed(2)) : ""} (${params.combosTwoDelta >= 0 ? "+" : ""}${params.combosTwoDelta} exact 2-card combos)`,
      detail:
        "Higher combo concentration increases table threat ceiling and bracket scrutiny even when average mana curves look similar.",
    });
  }

  // Simulation keepable vs flood/screw trade-offs
  if (params.simA && params.simB) {
    const keepDiff = params.simB.keepable_hand_rate - params.simA.keepable_hand_rate;
    const screwDiff = params.simB.mana_screw_rate - params.simA.mana_screw_rate;
    const floodDiff = params.simB.mana_flood_rate - params.simA.mana_flood_rate;

    if (keepDiff >= 0.025 && floodDiff >= 0.02) {
      highlights.push({
        id: "sim-keep-vs-flood",
        tone: "tradeoff",
        headline: `Opening Keepability rises (+${(keepDiff * 100).toFixed(1)}%) alongside higher Flood risk (+${(floodDiff * 100).toFixed(1)}%)`,
        detail:
          "Adding lands smooths 2–4 land opening sevens while raising the chance of drawing 7+ lands by turn 5.",
      });
    } else if (screwDiff >= 0.02 && floodDiff <= -0.02) {
      highlights.push({
        id: "sim-screw-vs-flood",
        tone: "tradeoff",
        headline: `Lower Flood risk (${(floodDiff * 100).toFixed(1)}%) traded for higher Early Mana Screw (+${(screwDiff * 100).toFixed(1)}%)`,
        detail:
          "Cutting lands trims flood tail risk in midgame draws at the expense of Turn-5 three-land consistency.",
      });
    }
  }

  if (params.antiSynergiesRemoved.length > 0 || params.antiSynergiesAdded.length > 0) {
    highlights.push({
      id: "anti-synergy-diff",
      tone:
        params.antiSynergiesRemoved.length >= params.antiSynergiesAdded.length ? "gain" : "caution",
      headline: `Lens Anti-Synergy Flags: ${params.antiSynergiesRemoved.length} resolved, ${params.antiSynergiesAdded.length} introduced`,
      detail: `Deckbuilding Score shifts ${params.deckbuildingDelta >= 0 ? "+" : ""}${params.deckbuildingDelta.toFixed(1)}%.`,
    });
  }

  if (highlights.length === 0) {
    highlights.push({
      id: "marginal-deltas",
      tone: "tradeoff",
      headline: `Small overall structural divergence (${params.powerDelta >= 0 ? "+" : ""}${params.powerDelta.toFixed(2)} Power, ${params.deckbuildingDelta >= 0 ? "+" : ""}${params.deckbuildingDelta.toFixed(1)}% Build)`,
      detail:
        "Evaluate card-level role swaps, interaction fit, and color fixing closely; small power or simulation differences may be within noise.",
    });
  }

  return highlights;
}

export function compareDeckAnalyses(
  sideA: ComparisonSideInput,
  sideB: ComparisonSideInput,
): DeckComparisonReport {
  const a = sideA.data;
  const b = sideB.data;

  const commanderDiff = diffSectionCards(a.commanders, b.commanders, "commander");
  const mainboardDiff = diffSectionCards(a.mainboard, b.mainboard, "mainboard");

  const gcDiff = setDiff(
    a.analysis.official_bracket.game_changers.map((g) => g.name),
    b.analysis.official_bracket.game_changers.map((g) => g.name),
  );

  const bPillars = new Map(b.analysis.pillars.map((p) => [p.key, p]));
  const pillars: PillarDeltaItem[] = a.analysis.pillars.map((pA) => {
    const pB = bPillars.get(pA.key);
    const scoreB = pB?.score ?? 0;
    return {
      key: pA.key,
      label: pA.label,
      scoreA: pA.score,
      scoreB,
      delta: scoreB - pA.score,
    };
  });

  // Mana curve overlay
  const curveA = new Map(a.analysis.mana_curve.map((bucket) => [bucket.cmc_label, bucket]));
  const curveB = new Map(b.analysis.mana_curve.map((bucket) => [bucket.cmc_label, bucket]));
  const labels = Array.from(
    new Set([
      ...a.analysis.mana_curve.map((c) => c.cmc_label),
      ...b.analysis.mana_curve.map((c) => c.cmc_label),
    ]),
  );
  const manaCurveOverlay: ManaCurveOverlayBucket[] = labels.map((label) => ({
    cmc_label: label,
    rawA: curveA.get(label)?.raw_count ?? 0,
    rawB: curveB.get(label)?.raw_count ?? 0,
    effA: curveA.get(label)?.effective_count ?? 0,
    effB: curveB.get(label)?.effective_count ?? 0,
  }));

  // Color fixing union
  const fixA = new Map(a.analysis.color_fixing.map((m) => [m.color, m]));
  const fixB = new Map(b.analysis.color_fixing.map((m) => [m.color, m]));
  const colorOrder = ["W", "U", "B", "R", "G", "C"];
  const allColors = Array.from(new Set([...fixA.keys(), ...fixB.keys()])).sort(
    (c1, c2) => colorOrder.indexOf(c1) - colorOrder.indexOf(c2),
  );
  const colorFixing: ColorFixingDeltaItem[] = allColors.map((color) => ({
    color,
    metricA: fixA.get(color) ?? null,
    metricB: fixB.get(color) ?? null,
  }));

  // Intelligence strategies union
  const stratA = new Map((a.intelligence?.strategies ?? []).map((s) => [s.archetype, s]));
  const stratB = new Map((b.intelligence?.strategies ?? []).map((s) => [s.archetype, s]));
  const allArchetypes = Array.from(new Set([...stratA.keys(), ...stratB.keys()])).sort();
  const strategies: StrategyDeltaItem[] = allArchetypes.map((archetype) => {
    const sA = stratA.get(archetype);
    const sB = stratB.get(archetype);
    return {
      archetype,
      status: sA && sB ? "shared" : sB ? "gained" : "lost",
      commanderAnchoredA: (sA?.commanders.length ?? 0) > 0,
      commanderAnchoredB: (sB?.commanders.length ?? 0) > 0,
      directSupportA: sA?.direct_support.length ?? 0,
      directSupportB: sB?.direct_support.length ?? 0,
      supportA: sA?.support.length ?? 0,
      supportB: sB?.support.length ?? 0,
      edgeCountA: sA?.untruncated_edge_count ?? sA?.edge_count ?? 0,
      edgeCountB: sB?.untruncated_edge_count ?? sB?.edge_count ?? 0,
    };
  });

  // Lens adjustments diff
  const enablerDiff = setDiff(a.lens_evaluation.enablers, b.lens_evaluation.enablers);
  const payoffDiff = setDiff(a.lens_evaluation.payoffs, b.lens_evaluation.payoffs);
  const antiDiff = setDiff(
    a.analysis.anti_synergies.map((x) => x.name),
    b.analysis.anti_synergies.map((x) => x.name),
  );

  // Combo diff by Spellbook combo id
  const exactA = getExactCombos(a);
  const exactB = getExactCombos(b);
  const exactIdA = new Set(exactA.map((c) => c.id));
  const exactIdB = new Set(exactB.map((c) => c.id));
  const addedExact = exactB.filter((c) => !exactIdA.has(c.id));
  const removedExact = exactA.filter((c) => !exactIdB.has(c.id));

  // Simulation diff & turn overlay
  const { rows: simRows, smallDifferenceNoiseRisk } = buildSimulationMetricRows(
    a.simulation,
    b.simulation,
  );
  const turnMapA = new Map((a.simulation?.mana_by_turn ?? []).map((p) => [p.turn, p.avg_mana]));
  const turnMapB = new Map((b.simulation?.mana_by_turn ?? []).map((p) => [p.turn, p.avg_mana]));
  const allTurns = Array.from(new Set([...turnMapA.keys(), ...turnMapB.keys()])).sort(
    (t1, t2) => t1 - t2,
  );
  const turnOverlay: SimulationTurnCompareRow[] = allTurns.map((turn) => ({
    turn,
    avgA: turnMapA.has(turn) ? Number((turnMapA.get(turn) ?? 0).toFixed(2)) : null,
    avgB: turnMapB.has(turn) ? Number((turnMapB.get(turn) ?? 0).toFixed(2)) : null,
  }));

  const eventComparisons: EventCheckpointComparison[] = [
    ...compareEventCheckpoints(
      "commander",
      "Commander Cast",
      a.simulation?.commander_event,
      b.simulation?.commander_event,
    ),
    ...compareEventCheckpoints(
      "payoff",
      "Lens Payoff",
      a.simulation?.payoff_event,
      b.simulation?.payoff_event,
    ),
  ];
  const hasConfidenceIntervals = eventComparisons.some((c) => c.intervalsOverlap !== null);

  const powerDelta = b.analysis.power_rating - a.analysis.power_rating;
  const deckbuildingDelta = b.analysis.deckbuilding_score - a.analysis.deckbuilding_score;
  const effectiveAvgCmcDelta = b.analysis.effective_avg_cmc - a.analysis.effective_avg_cmc;

  const tradeOffs = buildTradeOffHighlights({
    labelA: sideA.label,
    labelB: sideB.label,
    powerDelta,
    deckbuildingDelta,
    officialBracketA: a.analysis.official_bracket.official_bracket,
    officialBracketB: b.analysis.official_bracket.official_bracket,
    effectiveAvgCmcDelta,
    pillars,
    combosTwoDelta: b.combos.two_card_combos.length - a.combos.two_card_combos.length,
    simA: a.simulation,
    simB: b.simulation,
    antiSynergiesAdded: antiDiff.added,
    antiSynergiesRemoved: antiDiff.removed,
  });

  const engineA = a.engine_version ?? sideA.engineVersion;
  const engineB = b.engine_version ?? sideB.engineVersion;
  const formulaA = a.formula_version ?? sideA.formulaVersion ?? null;
  const formulaB = b.formula_version ?? sideB.formulaVersion ?? null;

  const comboStatusA = a.combos_status ?? null;
  const comboStatusB = b.combos_status ?? null;
  const comboUnavailableA = resolveComboLookupUnavailable(a);
  const comboUnavailableB = resolveComboLookupUnavailable(b);

  const normalizedSideA: ComparisonSideInput = {
    ...sideA,
    engineVersion: engineA,
    formulaVersion: formulaA,
  };
  const normalizedSideB: ComparisonSideInput = {
    ...sideB,
    engineVersion: engineB,
    formulaVersion: formulaB,
  };

  return {
    sideA: normalizedSideA,
    sideB: normalizedSideB,
    engineVersionMismatch: Boolean(engineA && engineB) && engineA !== engineB,
    formulaVersionMismatch: Boolean(formulaA && formulaB) && formulaA !== formulaB,
    commandersChanged:
      commanderDiff.added.length > 0 || commanderDiff.removed.length > 0,
    commandersAdded: commanderDiff.added,
    commandersRemoved: commanderDiff.removed,
    cardsAdded: mainboardDiff.added,
    cardsRemoved: mainboardDiff.removed,
    unchangedMainboardCopies: mainboardDiff.unchangedCopies,
    powerA: a.analysis.power_rating,
    powerB: b.analysis.power_rating,
    powerDelta,
    deckbuildingA: a.analysis.deckbuilding_score,
    deckbuildingB: b.analysis.deckbuilding_score,
    deckbuildingDelta,
    officialBracketA: a.analysis.official_bracket.official_bracket,
    officialBracketB: b.analysis.official_bracket.official_bracket,
    effectiveBracketA: a.analysis.effective_bracket,
    effectiveBracketB: b.analysis.effective_bracket,
    gameChangersAdded: gcDiff.added,
    gameChangersRemoved: gcDiff.removed,
    fastManaDelta:
      b.analysis.official_bracket.permanent_fast_mana_count -
      a.analysis.official_bracket.permanent_fast_mana_count,
    pillars,
    totalLandsA: a.analysis.total_lands,
    totalLandsB: b.analysis.total_lands,
    untappedRatioA: a.analysis.untapped_land_ratio,
    untappedRatioB: b.analysis.untapped_land_ratio,
    rawAvgCmcA: a.analysis.raw_avg_cmc,
    rawAvgCmcB: b.analysis.raw_avg_cmc,
    effectiveAvgCmcA: a.analysis.effective_avg_cmc,
    effectiveAvgCmcB: b.analysis.effective_avg_cmc,
    manaCurveOverlay,
    colorFixing,
    strategies,
    intelligenceSummary: {
      hasA: Boolean(a.intelligence),
      hasB: Boolean(b.intelligence),
      totalLinksA: a.intelligence?.total_links ?? null,
      totalLinksB: b.intelligence?.total_links ?? null,
      truncatedA: Boolean(a.intelligence && a.intelligence.total_links > a.intelligence.links.length),
      truncatedB: Boolean(b.intelligence && b.intelligence.total_links > b.intelligence.links.length),
    },
    lensChanges: {
      activeLensesA: a.analysis.active_lenses.map((l) => l.display_name),
      activeLensesB: b.analysis.active_lenses.map((l) => l.display_name),
      enablersAdded: enablerDiff.added,
      enablersRemoved: enablerDiff.removed,
      payoffsAdded: payoffDiff.added,
      payoffsRemoved: payoffDiff.removed,
      antiSynergiesAdded: antiDiff.added,
      antiSynergiesRemoved: antiDiff.removed,
    },
    combos: {
      warningA: a.combo_warning,
      warningB: b.combo_warning,
      statusA: comboStatusA,
      statusB: comboStatusB,
      unavailableA: comboUnavailableA,
      unavailableB: comboUnavailableB,
      exactTotalA: a.combos.total_exact_combos,
      exactTotalB: b.combos.total_exact_combos,
      twoCardDelta: b.combos.two_card_combos.length - a.combos.two_card_combos.length,
      threeCardDelta: b.combos.three_card_combos.length - a.combos.three_card_combos.length,
      fourPlusDelta: b.combos.four_plus_card_combos.length - a.combos.four_plus_card_combos.length,
      nearDelta: b.combos.total_near_combos - a.combos.total_near_combos,
      addedExact,
      removedExact,
    },
    simulation: {
      hasA: Boolean(a.simulation),
      hasB: Boolean(b.simulation),
      iterationsA: a.simulation?.iterations ?? null,
      iterationsB: b.simulation?.iterations ?? null,
      metricRows: simRows,
      turnOverlay,
      eventComparisons,
      hasConfidenceIntervals,
      smallDifferenceNoiseRisk,
    },
    tradeOffs,
  };
}
