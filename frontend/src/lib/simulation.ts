import type {
  DeckAnalyzeResponse,
  EventCurveSummary,
  EventTurnMetric,
  ScenarioSimulationResult,
  SimulationReportPayload,
} from "../types/api.ts";

export interface SimulationTurnRow {
  turn: number;
  avg_mana: number;
  p25_mana: number | null;
  p75_mana: number | null;
  iqr_base: number;
  iqr_spread: number;
  baseline_mana: number;
  delta_vs_baseline: number;
}

export interface OpeningHandBreakdown {
  keepableRate: number;
  redrawRate: number;
}

export interface LandFailureBreakdown {
  screwRate: number;
  balancedRate: number;
  floodRate: number;
}

export interface ModeledSimulationInputs {
  commanderNames: string[];
  lowestCommanderCmc: number | null;
  totalLands: number;
  untappedLandRatio: number;
  rampCount: number;
  fastManaCount: number;
  drawCount: number;
  enablers: string[];
  payoffs: string[];
  rawAvgCmc: number;
  effectiveAvgCmc: number;
}

export interface FutureSimulationScenarioSlot {
  id:
    | "interaction_removal"
    | "boardwipe_recovery"
    | "commander_removal"
    | "combat_development"
    | "combo_assembly"
    | "multiplayer_pods";
  title: string;
  category: string;
  status: "planned";
  backendHook: string;
  description: string;
  plannedMetrics: string[];
}

export function formatSimRate(
  value: number | null | undefined,
  options?: { zeroLabel?: string },
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "Unknown";
  }
  if (value === 0 && options?.zeroLabel) {
    return options.zeroLabel;
  }
  return `${(value * 100).toFixed(1)}%`;
}

export function extractEventCurveCheckpoints(
  curve: EventCurveSummary | null | undefined,
  preferredTurns: number[] = [3, 4, 5, 6],
): EventTurnMetric[] {
  if (!curve || !Array.isArray(curve.checkpoints) || curve.checkpoints.length === 0) {
    return [];
  }
  const byTurn = new Map<number, EventTurnMetric>();
  for (const cp of curve.checkpoints) {
    if (Number.isFinite(cp.turn) && Number.isFinite(cp.rate)) {
      byTurn.set(cp.turn, cp);
    }
  }
  if (preferredTurns.length > 0) {
    const picked = preferredTurns
      .map((turn) => byTurn.get(turn))
      .filter((cp): cp is EventTurnMetric => Boolean(cp));
    if (picked.length > 0) {
      return picked;
    }
  }
  return Array.from(byTurn.values()).sort((a, b) => a.turn - b.turn);
}

export function formatEventCheckpointRange(metric: EventTurnMetric): string {
  const low = `${(metric.ci_low * 100).toFixed(1)}%`;
  const high = `${(metric.ci_high * 100).toFixed(1)}%`;
  return `${low}–${high}`;
}

export function getScenarioResult(
  simulation: SimulationReportPayload | null | undefined,
  scenarioId: string,
): ScenarioSimulationResult | null {
  if (!simulation?.scenarios) return null;
  return simulation.scenarios[scenarioId] ?? null;
}

export function formatSimTurn(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "Unknown";
  }
  return `T${value.toFixed(2)}`;
}

export function buildTurnManaRows(simulation: SimulationReportPayload): SimulationTurnRow[] {
  const sourcePoints =
    simulation.mana_by_turn.length > 0
      ? simulation.mana_by_turn
      : [
          { turn: 2, avg_mana: simulation.avg_mana_t2, p25_mana: null, p75_mana: null },
          { turn: 3, avg_mana: simulation.avg_mana_t3, p25_mana: null, p75_mana: null },
          { turn: 4, avg_mana: simulation.avg_mana_t4, p25_mana: null, p75_mana: null },
          { turn: 5, avg_mana: simulation.avg_mana_t5, p25_mana: null, p75_mana: null },
        ];

  return sourcePoints.map((point) => {
    const avg = Number(point.avg_mana.toFixed(2));
    const p25 = point.p25_mana;
    const p75 = point.p75_mana;
    const hasQuartiles = p25 !== null && p75 !== null;
    return {
      turn: point.turn,
      avg_mana: avg,
      p25_mana: p25,
      p75_mana: p75,
      iqr_base: p25 ?? 0,
      iqr_spread: hasQuartiles ? Math.max(0, Number((p75 - p25).toFixed(2))) : 0,
      baseline_mana: point.turn,
      delta_vs_baseline: Number((avg - point.turn).toFixed(2)),
    };
  });
}

export function computeOpeningHandBreakdown(
  simulation: SimulationReportPayload,
): OpeningHandBreakdown {
  const keepableRate = Math.min(1, Math.max(0, simulation.keepable_hand_rate));
  return {
    keepableRate,
    redrawRate: Math.max(0, 1 - keepableRate),
  };
}

export function computeLandFailureBreakdown(
  simulation: SimulationReportPayload,
): LandFailureBreakdown {
  const screwRate = Math.min(1, Math.max(0, simulation.mana_screw_rate));
  const floodRate = Math.min(1 - screwRate, Math.max(0, simulation.mana_flood_rate));
  const balancedRate = Math.max(0, 1 - screwRate - floodRate);
  return {
    screwRate,
    balancedRate,
    floodRate,
  };
}

export function summarizeModeledInputs(data: DeckAnalyzeResponse): ModeledSimulationInputs {
  const commanderCmcs = data.commanders
    .map((c) => Math.ceil(c.cmc))
    .filter((cmc) => Number.isFinite(cmc) && cmc >= 0);

  return {
    commanderNames: data.commanders.map((c) => c.name ?? c.input_name),
    lowestCommanderCmc: commanderCmcs.length > 0 ? Math.min(...commanderCmcs) : null,
    totalLands: data.analysis.total_lands,
    untappedLandRatio: data.analysis.untapped_land_ratio,
    rampCount: data.analysis.role_counts.ramp ?? 0,
    fastManaCount: data.analysis.role_counts.fast_mana ?? 0,
    drawCount: data.analysis.role_counts.draw ?? 0,
    enablers: data.lens_evaluation.enablers,
    payoffs: data.lens_evaluation.payoffs,
    rawAvgCmc: data.analysis.raw_avg_cmc,
    effectiveAvgCmc: data.analysis.effective_avg_cmc,
  };
}

export const GOLDFISH_V1_ASSUMPTIONS: {
  modeled: string[];
  notModeled: string[];
} = {
  modeled: [
    "Deterministic Monte Carlo shuffles across independent opening-hand trials over the active turn window.",
    "One free Commander mulligan: keeps opening 7-card hands with 2–4 lands; otherwise takes one full 7-card redraw.",
    "Drops up to one land per turn, prioritizing untapped lands before enters-tapped lands.",
    "Casts the lowest-CMC commander once available mana covers printed cost, unlocking Lens eCMC discounts once an enabler is online.",
    "Credits recurring mana rocks, mana dorks, and battlefield land searches as persistent +1 mana (+2 for Sol Ring) from subsequent turns.",
    "Tracks Mana Screw (<3 lands) and Mana Flood (7+ lands) over the first 12 drawn cards (turn 5 baseline).",
  ],
  notModeled: [
    "Unopposed solitaire only — zero opponent interaction, counterspells, targeted removal, or board wipes.",
    "Does not check colored mana pips or fetchland color sequencing during simulated turns (color odds are calculated separately in the Color Fixing panel).",
    "Does not execute card-draw spells, tutors, rituals, X-cost scaling, or MDFC land back faces in v1.",
    "Does not model combat damage, commander damage, multiplayer pod dynamics, or live combo assembly (Combo Assembly Turn = Unknown).",
    "Per-turn reach checkpoints (e.g., By T4 / By T5), waiting turns, and 95% Wilson confidence intervals are not yet exported on the live API.",
  ],
};

export const FUTURE_SIMULATION_SCENARIOS: FutureSimulationScenarioSlot[] = [
  {
    id: "interaction_removal",
    title: "Targeted Disruption & Counterpressure",
    category: "Interaction Scenarios",
    status: "planned",
    backendHook: "simulation.scenarios.interaction_removal",
    description:
      "Evaluates resilience when opponents spend spot removal or counterspells against key engines or combo lines.",
    plannedMetrics: ["Protection Save Rate", "Engine Continuity By T6", "Disrupted Delay (Turns)"],
  },
  {
    id: "boardwipe_recovery",
    title: "Sweeper & Boardwipe Recovery",
    category: "Stress Tests",
    status: "planned",
    backendHook: "simulation.scenarios.boardwipe_recovery",
    description:
      "Injects scheduled table wraths (e.g., Turn 5 / Turn 8 wipes) to measure rebuild speed and non-creature velocity.",
    plannedMetrics: ["Post-Wipe Mana Recovery", "Threat Rebuild Turns", "Card Advantage Margin"],
  },
  {
    id: "commander_removal",
    title: "Commander Tax & Recast Stress",
    category: "Commander Resilience",
    status: "planned",
    backendHook: "simulation.scenarios.commander_removal",
    description:
      "Models repeated commander removal with escalating +2 commander tax using SequencedSimulator protection checks.",
    plannedMetrics: ["Recast Coverage (Tax +2/+4)", "Commanderless Plan Viability", "Protection Intercept Rate"],
  },
  {
    id: "combat_development",
    title: "Combat Clock & Board Development",
    category: "Board Presence",
    status: "planned",
    backendHook: "simulation.scenarios.combat_development",
    description:
      "Tracks power-on-board curves, evasion, token scaling, and lethal combat clocks under realistic blocking assumptions.",
    plannedMetrics: ["Power on Board (T4–T8)", "Commander Damage Window", "Token Generation Curve"],
  },
  {
    id: "combo_assembly",
    title: "Tutor-Assisted Combo Assembly",
    category: "Wincon Execution",
    status: "planned",
    backendHook: "simulation.avg_combo_assembly_turn",
    description:
      "Connects Spellbook exact combos with tutor destinations and protection windows to estimate protected assembly turns.",
    plannedMetrics: ["Protected Assembly Turn", "Tutor Bridge Rate", "By-T6 Combo Probability"],
  },
  {
    id: "multiplayer_pods",
    title: "4-Seat Multiplayer Pod Simulation",
    category: "Pod Dynamics",
    status: "planned",
    backendHook: "simulation.scenarios.multiplayer_pods",
    description:
      "Simulates 4-seat turn order, threat assessment, and multiplayer pacing calibrated against recorded match outcomes.",
    plannedMetrics: ["Seat-Adjusted Resource Parity", "Table Pressure Survival", "Pod Turn Distribution"],
  },
];
