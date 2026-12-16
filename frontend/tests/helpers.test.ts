import assert from "node:assert/strict";
import test from "node:test";

import { AnalysisLruCache, normalizeAnalyzeCacheKey } from "../src/lib/analysisCache.ts";
import { buildCardInspectorData, describeSacrificeActor } from "../src/lib/cardInspector.ts";
import { filterDecklistCards } from "../src/lib/cards.ts";
import { compareDeckAnalyses, compareEventCheckpoints, resolveComboLookupUnavailable } from "../src/lib/deckCompare.ts";
import {
  type StorageLike,
  clearAllSnapshots,
  deleteSnapshot,
  estimateHistoryStorageUsage,
  exportSnapshotsJson,
  loadSnapshots,
  parseImportedSnapshotsJson,
  reconstructDecklistText,
  saveSnapshot,
  suggestNextVersionName,
} from "../src/lib/historyStorage.ts";
import {
  buildIntelligenceLinkQueryPayload,
  formatArchetypeLabel,
  formatChannelLabel,
  getChannelArchetype,
  getLinkEvidence,
  isLiveLinkQueryEligible,
} from "../src/lib/intelligence.ts";
import {
  buildSafeReportFilename,
  formatDeckAnalysisMarkdown,
  formatDeckComparisonMarkdown,
} from "../src/lib/reportExport.ts";
import {
  FUTURE_SIMULATION_SCENARIOS,
  buildTurnManaRows,
  computeLandFailureBreakdown,
  computeOpeningHandBreakdown,
  extractEventCurveCheckpoints,
  formatSimRate,
  formatSimTurn,
  getScenarioResult,
} from "../src/lib/simulation.ts";
import {
  buildSynergyIndex,
  extractTwoHopChains,
  filterSynergyLinks,
} from "../src/lib/synergy.ts";
import type {
  DeckAnalyzeResponse,
  EventCurveSummary,
  ResolvedDeckCard,
  ScenarioSimulationResult,
} from "../src/types/api.ts";

function makeCard(
  name: string,
  section: "commander" | "mainboard",
  cmc = 2,
  typeLine = "Artifact",
  oracleText = "{T}: Add {C}.",
): ResolvedDeckCard {
  return {
    input_name: name,
    quantity: 1,
    section,
    resolved: true,
    match_method: "exact_name",
    similarity: null,
    oracle_id: `oid-${name.toLowerCase().replace(/\s+/g, "-")}`,
    name,
    front_face_name: name,
    layout: "normal",
    mana_cost: cmc > 0 ? `{${cmc}}` : "",
    cmc,
    type_line: typeLine,
    oracle_text: oracleText,
    colors: [],
    color_identity: ["U"],
    keywords: [],
    legalities: { commander: "legal" },
    edhrec_rank: 500,
    prices: {},
    image_uris: {},
    card_faces: [],
    oracle_tags: typeLine.includes("Land") ? ["land"] : ["ramp"],
  };
}

function makeFixtureResponse(overrides?: Partial<DeckAnalyzeResponse>): DeckAnalyzeResponse {
  const cmd = makeCard("Jace, Multiverse Architect", "commander", 4, "Legendary Planeswalker — Jace", "+1: Draw a card.");
  const solRing = makeCard("Sol Ring", "mainboard", 1);
  const hullbreaker = makeCard("Hullbreaker Horror", "mainboard", 7, "Creature — Kraken Horror", "Flash");
  const island = makeCard("Island", "mainboard", 0, "Basic Land — Island", "{T}: Add {U}.");

  return {
    source_type: "sample",
    sample_deck_id: "jace_polymorph",
    source_url: null,
    deck_name: "Jace Test",
    deck_hash: "deadbeef12345678",
    commanders: [cmd],
    mainboard: [solRing, hullbreaker, island],
    ignored_cards: [],
    unresolved_cards: [],
    legality: {
      is_legal: true,
      total_cards: 100,
      commander_count: 1,
      mainboard_count: 99,
      color_identity: ["U"],
      errors: [],
      warnings: [],
    },
    combos: {
      deck_hash: "deadbeef12345678",
      cached: false,
      total_exact_combos: 1,
      total_near_combos: 0,
      commander_combo_count: 0,
      two_card_combos: [
        {
          id: "combo-1",
          piece_count: 2,
          pieces: [
            {
              name: "Sol Ring",
              oracle_id: null,
              quantity: 1,
              must_be_commander: false,
              is_in_deck: true,
              is_commander: false,
              image_uri: null,
            },
            {
              name: "Hullbreaker Horror",
              oracle_id: null,
              quantity: 1,
              must_be_commander: false,
              is_in_deck: true,
              is_commander: false,
              image_uri: null,
            },
          ],
          template_requirements: [],
          missing_cards: [],
          uses_commander: false,
          identity: "U",
          mana_needed: "{2}",
          prerequisites: [],
          description: "Loops mana rocks",
          produces: ["Infinite colorless mana"],
          bracket_tag: "4",
          popularity: null,
          salt: null,
        },
      ],
      three_card_combos: [],
      four_plus_card_combos: [],
      near_combos: [],
    },
    combo_warning: null,
    lens_evaluation: {
      active_lenses: [
        {
          lens_type: "POLYMORPH_CHEAT_LENS",
          display_name: "Polymorph / Cheat Lens",
          source: "rule_detector",
          confidence: 0.9,
          commanders_matched: ["Jace, Multiverse Architect"],
          activation_reasons: ["Polymorph clause"],
          rule_modifiers: [],
          config: {},
        },
      ],
      card_adjustments: {},
      raw_avg_cmc: 4.0,
      effective_avg_cmc: 2.5,
      enablers: ["Sol Ring"],
      payoffs: ["Hullbreaker Horror"],
      multipliers: [],
      anti_synergies: [],
      baseline_adjustments: {},
    },
    analysis: {
      deck_name: "Jace Test",
      power_rating: 6.4,
      deckbuilding_score: 72.5,
      official_bracket: {
        ruleset_version: "2026-12",
        official_bracket: 3,
        bracket_name: "Clash",
        allowed_in_bracket_1: false,
        game_changer_count: 0,
        permanent_fast_mana_count: 0,
        game_changers: [],
        two_card_combo_ids: ["combo-1"],
        mass_land_denial_cards: [],
        extra_turn_cards: [],
        multi_extra_turn_intent: false,
        reasons: [],
        downgrade_suggestions: [],
      },
      effective_bracket: 3,
      effective_bracket_name: "Clash",
      mismatch_alert: {
        has_mismatch: false,
        direction: "aligned",
        headline: "Aligned",
        explanation: "Matches",
      },
      active_lenses: [],
      raw_avg_cmc: 4.0,
      effective_avg_cmc: 2.5,
      pillars: [
        { key: "card_quality", label: "Card Quality", score: 6.2, weight: 0.14, summary: "", formula: "", used_simulation: false, contributors: [] },
        { key: "synergy", label: "Synergy", score: 7.1, weight: 0.18, summary: "", formula: "", used_simulation: false, contributors: [] },
        { key: "wincons_combos", label: "Wincons & Combos", score: 6.5, weight: 0.18, summary: "", formula: "", used_simulation: false, contributors: [] },
        { key: "effective_speed", label: "Effective Speed", score: 6.8, weight: 0.2, summary: "eCMC 2.5", formula: "", used_simulation: false, contributors: [] },
        { key: "interaction_resilience", label: "Interaction", score: 6.0, weight: 0.15, summary: "", formula: "", used_simulation: false, contributors: [] },
        { key: "mana_base_consistency", label: "Mana Base", score: 5.9, weight: 0.15, summary: "", formula: "", used_simulation: false, contributors: [] },
      ],
      mana_curve: [
        { cmc_label: "1", raw_count: 1, effective_count: 1 },
        { cmc_label: "6+", raw_count: 1, effective_count: 0 },
      ],
      color_fixing: [],
      untapped_land_ratio: 1,
      total_lands: 36,
      role_counts: { ramp: 8, fast_mana: 1, draw: 10 },
      anti_synergies: [],
      top_synergy_cards: [],
      card_breakdowns: [
        {
          name: "Sol Ring",
          section: "mainboard",
          quantity: 1,
          raw_cmc: 1,
          effective_cmc: 1,
          roles: ["ramp"],
          lens_role: "enabler",
          synergy_delta: 0.5,
          quality_score: 9.0,
          applied_lenses: ["POLYMORPH_CHEAT_LENS"],
          anti_synergy_reason: null,
          notes: [],
        },
        {
          name: "Hullbreaker Horror",
          section: "mainboard",
          quantity: 1,
          raw_cmc: 7,
          effective_cmc: 4,
          roles: ["finisher"],
          lens_role: "payoff",
          synergy_delta: 1.5,
          quality_score: 8.5,
          applied_lenses: ["POLYMORPH_CHEAT_LENS"],
          anti_synergy_reason: null,
          notes: [],
        },
      ],
      improvements: [],
      used_simulation: false,
    },
    simulation: {
      iterations: 1000,
      turns: 10,
      seed: 42,
      avg_mana_t2: 2.1,
      avg_mana_t3: 3.4,
      avg_mana_t4: 4.5,
      avg_mana_t5: 5.3,
      commander_cast_rate: 0.98,
      lens_payoff_rate: 0.91,
      avg_commander_cast_turn: 4.8,
      avg_lens_payoff_turn: 6.2,
      keepable_hand_rate: 0.7,
      mana_screw_rate: 0.05,
      mana_flood_rate: 0.08,
      avg_combo_assembly_turn: null,
      color_hit_rate_t3: null,
      mana_by_turn: [
        { turn: 1, avg_mana: 0.9, p25_mana: 1, p75_mana: 1 },
        { turn: 2, avg_mana: 2.1, p25_mana: 2, p75_mana: 2 },
      ],
    },
    simulation_warning: null,
    intelligence: {
      profiles: [
        {
          name: "Sol Ring",
          commander: false,
          signals: [
            { channel: "noncreature_spell", direction: "provides", evidence: "Artifact", origin: "type" },
          ],
        },
        {
          name: "Jace, Multiverse Architect",
          commander: true,
          signals: [
            { channel: "polymorph", direction: "uses", evidence: "Reveal creature", origin: "text" },
            { channel: "topdeck", direction: "provides", evidence: "+1 put card on top", origin: "text" },
          ],
        },
        {
          name: "Hullbreaker Horror",
          commander: false,
          signals: [
            { channel: "noncreature_spell", direction: "uses", evidence: "Whenever you cast noncreature", origin: "text" },
            { channel: "polymorph", direction: "provides", evidence: "High CMC Creature", origin: "type" },
          ],
        },
      ],
      strategies: [
        {
          archetype: "polymorph",
          commanders: ["Jace, Multiverse Architect"],
          direct_support: ["Hullbreaker Horror"],
          support: ["Sol Ring", "Hullbreaker Horror"],
          recipients: ["Jace, Multiverse Architect"],
          edge_count: 2,
        },
      ],
      links: [
        { source: "Sol Ring", target: "Hullbreaker Horror", channel: "noncreature_spell" },
        { source: "Hullbreaker Horror", target: "Jace, Multiverse Architect", channel: "polymorph" },
      ],
      total_links: 2,
      skipped: [],
    },
    ...overrides,
  };
}

class MemoryStorage implements StorageLike {
  private map = new Map<string, string>();
  getItem(key: string): string | null {
    return this.map.get(key) ?? null;
  }
  setItem(key: string, value: string): void {
    this.map.set(key, value);
  }
  removeItem(key: string): void {
    this.map.delete(key);
  }
}

test("AnalysisLruCache normalizes keys, evicts LRU at capacity, and honors bypass_combo_cache", () => {
  const keyA = normalizeAnalyzeCacheKey({
    decklist_text: "  1 Sol Ring \n",
    commander_overrides: [" Tymna ", "Kraum"],
  });
  const keyB = normalizeAnalyzeCacheKey({
    decklist_text: "1 Sol Ring",
    commander_overrides: ["kraum", "tymna"],
  });
  assert.equal(keyA, keyB);

  const cache = new AnalysisLruCache(2);
  const fixture = makeFixtureResponse();
  cache.set({ sample_deck_id: "s1" }, fixture);
  cache.set({ sample_deck_id: "s2" }, fixture);
  assert.ok(cache.get({ sample_deck_id: "s1" })); // Refresh s1 recency
  cache.set({ sample_deck_id: "s3" }, fixture); // Should evict s2
  assert.equal(cache.size, 2);
  assert.ok(cache.get({ sample_deck_id: "s1" }));
  assert.equal(cache.get({ sample_deck_id: "s2" }), null);
  assert.equal(cache.get({ sample_deck_id: "s1", bypass_combo_cache: true }), null);
});

test("simulation helpers derive exact quartile rows, failure complements, and honest null/0 formatting", () => {
  const fixture = makeFixtureResponse();
  const sim = fixture.simulation!;
  const rows = buildTurnManaRows(sim);
  assert.equal(rows.length, 2);
  assert.equal(rows[1].delta_vs_baseline, 0.1);

  const hand = computeOpeningHandBreakdown(sim);
  assert.equal(Number(hand.keepableRate.toFixed(2)), 0.7);
  assert.equal(Number(hand.redrawRate.toFixed(2)), 0.3);

  const land = computeLandFailureBreakdown(sim);
  assert.equal(Number(land.balancedRate.toFixed(2)), 0.87);

  assert.equal(formatSimRate(null), "Unknown");
  assert.equal(formatSimRate(0, { zeroLabel: "0.0% (0 hits)" }), "0.0% (0 hits)");
  assert.equal(formatSimTurn(null), "Unknown");

  for (const slot of FUTURE_SIMULATION_SCENARIOS) {
    assert.equal(slot.status, "planned");
  }
});

test("historyStorage saves, reconstructs decklists, exports/imports JSON, and deletes cleanly", () => {
  const storage = new MemoryStorage();
  const fixture = makeFixtureResponse();

  const listText = reconstructDecklistText(fixture);
  assert.match(listText, /^COMMANDER:\n1 Jace, Multiverse Architect/);
  assert.match(listText, /1 Sol Ring/);

  const first = saveSnapshot(
    { deckName: "Jace Poly", notes: "Initial", engineVersion: "0.4.0", response: fixture },
    storage,
  );
  assert.equal(first.snapshot.versionName, "v1");
  assert.equal(loadSnapshots(storage).length, 1);

  const nextName = suggestNextVersionName(first.snapshots, "Jace Poly", "jace, multiverse architect");
  assert.equal(nextName, "v2");

  const exported = exportSnapshotsJson(first.snapshots);
  const targetStorage = new MemoryStorage();
  const parsed = parseImportedSnapshotsJson(exported, loadSnapshots(targetStorage));
  assert.equal(parsed.imported.length, 1);
  assert.equal(parsed.skippedCount, 0);

  const dup = parseImportedSnapshotsJson(exported, first.snapshots);
  assert.equal(dup.imported.length, 0);
  assert.equal(dup.skippedCount, 1);

  const afterDel = deleteSnapshot(first.snapshot.id, storage);
  assert.equal(afterDel.length, 0);
  assert.equal(clearAllSnapshots(storage).length, 0);
});

test("deckCompare computes added/removed cards, pillar deltas, and trade-offs without null errors", () => {
  const base = makeFixtureResponse();
  const revised = makeFixtureResponse({
    mainboard: [
      makeCard("Sol Ring", "mainboard", 1),
      makeCard("Counterspell", "mainboard", 2, "Instant", "Counter target spell."),
      makeCard("Island", "mainboard", 0, "Basic Land — Island", "{T}: Add {U}."),
    ],
    simulation: null,
  });
  revised.analysis.pillars = revised.analysis.pillars.map((p) => {
    if (p.key === "effective_speed") return { ...p, score: 5.5 };
    if (p.key === "interaction_resilience") return { ...p, score: 7.4 };
    return p;
  });

  const report = compareDeckAnalyses(
    { label: "Baseline", engineVersion: "0.4.0", data: base },
    { label: "Interaction Build", engineVersion: "0.4.1", data: revised },
  );

  assert.equal(report.engineVersionMismatch, true);
  assert.deepEqual(
    report.cardsAdded.map((c) => c.name),
    ["Counterspell"],
  );
  assert.deepEqual(
    report.cardsRemoved.map((c) => c.name),
    ["Hullbreaker Horror"],
  );
  assert.ok(report.tradeOffs.some((t) => t.id === "interaction-vs-speed"));
  assert.equal(report.simulation.hasA, true);
  assert.equal(report.simulation.hasB, false);
});

test("intelligence, synergy index, and cardInspector build evidence and 2-hop chains accurately", () => {
  const fixture = makeFixtureResponse();
  const evidence = getLinkEvidence(fixture.intelligence!, fixture.intelligence!.links[0]);
  assert.equal(evidence.providerSignals[0]?.evidence, "Artifact");
  assert.equal(evidence.recipientSignals[0]?.evidence, "Whenever you cast noncreature");

  const idx = buildSynergyIndex(fixture);
  assert.equal(idx.limitedSupportCards.some((n) => n.name === "Sol Ring"), true);
  assert.equal(idx.limitedSupportCards.some((n) => n.name === "Island"), false);

  const filtered = filterSynergyLinks(fixture.intelligence!.links, idx, {
    selectedCard: "Hullbreaker Horror",
    archetype: "all",
    channel: "all",
    commanderOnly: false,
    searchQuery: "",
  });
  assert.equal(filtered.length, 2);

  const chains = extractTwoHopChains(fixture.intelligence!.links, idx.commanderNames);
  assert.equal(chains.length, 1);
  assert.equal(chains[0].bridge, "Hullbreaker Horror");

  const inspected = buildCardInspectorData(fixture, "Sol Ring");
  assert.equal(inspected.combos.length, 1);
  assert.equal(inspected.futureV3Metadata, null);
  assert.equal(inspected.v3Attributes, null);
});

test("R1-R5 readiness handles EventCurve Wilson CIs, combos_status unavailable, formulaVersion mismatches, V3+ attributes, and live scenarios", () => {
  const curveA: EventCurveSummary = {
    horizon: 10,
    waiting_turns: 4.1,
    median_turn: 4,
    checkpoints: [
      { turn: 3, rate: 0.42, ci_low: 0.39, ci_high: 0.45 },
      { turn: 4, rate: 0.72, ci_low: 0.69, ci_high: 0.75 },
    ],
  };
  const curveB: EventCurveSummary = {
    horizon: 10,
    waiting_turns: 3.4,
    median_turn: 3,
    checkpoints: [
      { turn: 3, rate: 0.44, ci_low: 0.41, ci_high: 0.47 },
      { turn: 4, rate: 0.84, ci_low: 0.81, ci_high: 0.87 },
      { turn: 5, rate: 0.93, ci_low: 0.91, ci_high: 0.95 },
    ],
  };

  const extracted = extractEventCurveCheckpoints(curveB, [3, 4, 5]);
  assert.deepEqual(
    extracted.map((cp) => cp.turn),
    [3, 4, 5],
  );

  const eventComparisons = compareEventCheckpoints("commander", "Commander Cast", curveA, curveB);
  assert.equal(eventComparisons.length, 3);
  assert.equal(eventComparisons[0]?.intervalsOverlap, true);
  assert.equal(eventComparisons[1]?.intervalsOverlap, false);
  assert.equal(eventComparisons[2]?.intervalsOverlap, null);

  const scenarioPayload: ScenarioSimulationResult = {
    scenario_id: "boardwipe_recovery",
    iterations: 500,
    commander_cast_rate: 0.78,
    commander_recast_rate: 0.61,
    post_wipe_mana_t6: 6.4,
    protection_saves: 42,
    limitations: ["Models Turn 5 symmetrical creature wipe only."],
  };

  const base = makeFixtureResponse({
    engine_version: "0.4.2",
    formula_version: "f-2026-12-a",
    combos_status: "unavailable",
    combo_warning: null,
  });
  base.simulation = {
    ...base.simulation!,
    commander_event: curveA,
    scenarios: { boardwipe_recovery: scenarioPayload },
  };
  base.intelligence = {
    ...base.intelligence!,
    profiles: [
      {
        name: "Sol Ring",
        commander: false,
        signals: base.intelligence!.profiles[0].signals,
        colors_produced: ["C"],
        activation_speed: "instant_speed",
        summoning_sick_relevant: false,
        conditions: ["Untapped on cast"],
        back_face_signals: [
          { channel: "artifact", direction: "provides", evidence: "Transform back", origin: "text" },
        ],
      },
      ...base.intelligence!.profiles.slice(1),
    ],
    strategies: [
      {
        ...base.intelligence!.strategies[0],
        untruncated_edge_count: 145,
        truncated_link_count: 25,
      },
    ],
  };

  assert.equal(resolveComboLookupUnavailable(base), true);
  assert.equal(getScenarioResult(base.simulation, "boardwipe_recovery")?.protection_saves, 42);
  assert.equal(getScenarioResult(base.simulation, "interaction_removal"), null);

  const v3Inspected = buildCardInspectorData(base, "Sol Ring");
  assert.deepEqual(v3Inspected.v3Attributes?.colorsProduced, ["C"]);
  assert.equal(v3Inspected.v3Attributes?.activationSpeed, "instant_speed");
  assert.equal(v3Inspected.v3Attributes?.summoningSickRelevant, false);
  assert.equal(v3Inspected.v3Attributes?.backFaceSignals.length, 1);

  const revised = makeFixtureResponse({
    engine_version: "0.4.2",
    formula_version: "f-2026-12-b",
    combos_status: "ok",
  });
  revised.simulation = {
    ...revised.simulation!,
    commander_event: curveB,
  };

  const compared = compareDeckAnalyses(
    { label: "Baseline", engineVersion: "0.4.0", data: base },
    { label: "Updated", engineVersion: "0.4.0", data: revised },
  );
  assert.equal(compared.engineVersionMismatch, false);
  assert.equal(compared.formulaVersionMismatch, true);
  assert.equal(compared.combos.unavailableA, true);
  assert.equal(compared.combos.unavailableB, false);
  assert.equal(compared.simulation.hasConfidenceIntervals, true);
  assert.equal(compared.strategies[0]?.edgeCountA, 145);

  const storage = new MemoryStorage();
  const saved = saveSnapshot(
    { deckName: "Provenance Test", engineVersion: "0.4.0", response: base },
    storage,
  );
  assert.equal(saved.snapshot.engineVersion, "0.4.2");
  assert.equal(saved.snapshot.formulaVersion, "f-2026-12-a");
});

test("reportExport formats single-deck and comparison Markdown honestly and historyStorage estimates UTF-8 quota usage", () => {
  const fixture = makeFixtureResponse({
    engine_version: "0.4.2",
    formula_version: "f-2026-12-a",
  });
  fixture.simulation = {
    ...fixture.simulation!,
    commander_event: {
      horizon: 10,
      waiting_turns: 3.6,
      median_turn: 4,
      checkpoints: [{ turn: 4, rate: 0.78, ci_low: 0.75, ci_high: 0.81 }],
    },
  };

  const md = formatDeckAnalysisMarkdown(fixture, { generatedAt: "2026-12-15T15:30:00Z" });
  assert.match(md, /# MTGRanking Report — Jace Test/);
  assert.match(md, /Power Rating \(Reference Score\):.*6\.40 \/ 10\.0/);
  assert.match(md, /95% Wilson CI, sampling error only/);
  assert.match(md, /never multiplayer win probability/);

  const staticUnavailable = makeFixtureResponse({
    combos_status: "unavailable",
    combo_warning: "Spellbook timeout",
    simulation: null,
  });
  const mdFallback = formatDeckAnalysisMarkdown(staticUnavailable, {
    engineVersion: "0.4.2",
    generatedAt: "2026-12-15T15:30:00Z",
  });
  assert.match(mdFallback, /Lookup Unavailable \(Coverage Unknown/);
  assert.match(mdFallback, /Static Analysis Only \(Simulation Unavailable\)/);

  const report = compareDeckAnalyses(
    { label: "v1", engineVersion: "0.4.2", data: fixture },
    { label: "v2", engineVersion: "0.4.2", data: staticUnavailable },
  );
  const compMd = formatDeckComparisonMarkdown(report, { generatedAt: "2026-12-15T15:30:00Z" });
  assert.match(compMd, /never declares an automatic winner/);
  assert.match(compMd, /Incomplete Lookup Notice/);
  assert.match(compMd, /Fixed-Horizon EventCurve Checkpoints \(95% Wilson CIs\)/);

  const filename = buildSafeReportFilename("mtgranking-report", "Jace, Multiverse Architect!");
  assert.match(filename, /^mtgranking-report-jace-multiverse-architect-\d{4}-\d{2}-\d{2}\.md$/);

  const emptyStorage = new MemoryStorage();
  const emptyUsage = estimateHistoryStorageUsage(emptyStorage);
  assert.equal(emptyUsage.bytesUsed, 0);
  assert.equal(emptyUsage.snapshotCount, 0);
  assert.equal(emptyUsage.warningLevel, "ok");

  saveSnapshot({ deckName: "Usage Check", engineVersion: "0.4.2", response: fixture }, emptyStorage);
  const filledUsage = estimateHistoryStorageUsage(emptyStorage);
  assert.ok(filledUsage.bytesUsed > 500);
  assert.equal(filledUsage.snapshotCount, 1);
  assert.equal(filledUsage.warningLevel, "ok");
});

test("R3 intelligence link query helpers enforce backend bounds, skip unresolved cards, and lock historical snapshots", () => {
  const base = makeFixtureResponse();
  const truncatedIntel = {
    ...base.intelligence!,
    total_links: 487,
    skipped: ["Bogus Missing Card"],
    profiles: [
      { name: "Talrand, Sky Summoner", commander: true, signals: [] },
      { name: "Sol Ring", commander: false, signals: [] },
      { name: "Sol Ring", commander: false, signals: [] },
      { name: "Hullbreaker Horror", commander: false, signals: [] },
    ],
  };

  assert.deepEqual(isLiveLinkQueryEligible(truncatedIntel, true), {
    eligible: false,
    reason: "historical_snapshot",
  });
  assert.deepEqual(isLiveLinkQueryEligible(null, false), {
    eligible: false,
    reason: "missing_intelligence",
  });
  assert.deepEqual(isLiveLinkQueryEligible(base.intelligence!, false), {
    eligible: false,
    reason: "complete_in_preview",
  });
  assert.deepEqual(isLiveLinkQueryEligible(truncatedIntel, false), {
    eligible: true,
    reason: "ready",
  });

  const payload = buildIntelligenceLinkQueryPayload(truncatedIntel, {
    cardName: "sol ring",
    archetype: "all",
    offset: -10,
    limit: 200,
  });
  assert.deepEqual(payload, {
    commanders: ["Talrand, Sky Summoner"],
    mainboard: ["Sol Ring", "Hullbreaker Horror"],
    card_name: "Sol Ring",
    archetype: null,
    offset: 0,
    limit: 200,
  });

  const scopedPayload = buildIntelligenceLinkQueryPayload(truncatedIntel, {
    cardName: null,
    archetype: "tokens",
    offset: 200,
    limit: 999,
  });
  assert.deepEqual(scopedPayload, {
    commanders: ["Talrand, Sky Summoner"],
    mainboard: ["Sol Ring", "Hullbreaker Horror"],
    card_name: null,
    archetype: "tokens",
    offset: 200,
    limit: 500,
  });

  // Card outside resolved profiles returns null rather than triggering HTTP 422.
  assert.equal(
    buildIntelligenceLinkQueryPayload(truncatedIntel, { cardName: "Bogus Missing Card" }),
    null,
  );

  // Oversized decks (>100 resolved names) or >2 commanders are rejected pre-flight.
  const hugeProfiles = Array.from({ length: 101 }, (_, idx) => ({
    name: `Card ${idx + 1}`,
    commander: idx === 0,
    signals: [],
  }));
  const oversizedIntel = { ...truncatedIntel, profiles: hugeProfiles };
  assert.deepEqual(isLiveLinkQueryEligible(oversizedIntel, false), {
    eligible: false,
    reason: "exceeds_deck_limit",
  });
});

test("intelligence formatting and R4 card inspector handle PR #35 sacrifice metadata and channel-archetype parity", () => {
  assert.equal(formatChannelLabel("defender"), "Defender");
  assert.equal(formatChannelLabel("sacrifice_enchantment"), "Sacrifice Enchantment");
  assert.equal(formatChannelLabel("sacrifice_land"), "Sacrifice Land");
  assert.equal(formatChannelLabel("party_role:wizard"), "Party Role: Wizard");
  assert.equal(formatArchetypeLabel("defender"), "Defender / Toughness Attack");

  // Maintain 1-to-1 parity with backend strategy.py FAMILY mapping.
  assert.equal(getChannelArchetype("sacrifice_creature"), "aristocrats");
  assert.equal(getChannelArchetype("sacrifice_land"), "sacrifice_land");
  assert.equal(getChannelArchetype("defender"), "defender");

  const fixture = makeFixtureResponse();
  fixture.intelligence = {
    ...fixture.intelligence!,
    profiles: [
      {
        name: "Sol Ring",
        commander: false,
        signals: [],
        sacrifice_choices: [
          {
            actor: "controller",
            timing: "activate",
            kinds: ["creature", "artifact"],
            another: true,
            optional: false,
            prefix: "Sacrifice another creature or artifact:",
            evidence: "Sacrifice another creature or artifact: Draw a card.",
          },
        ],
        unparsed_sacrifices: ["As an additional cost, sacrifice an artifact or pay {2}."],
      },
      ...fixture.intelligence!.profiles.slice(1),
    ],
  };

  const inspected = buildCardInspectorData(fixture, "Sol Ring");
  assert.equal(inspected.v3Attributes?.sacrificeChoices.length, 1);
  assert.equal(inspected.v3Attributes?.sacrificeChoices[0]?.actor, "controller");
  assert.deepEqual(inspected.v3Attributes?.sacrificeChoices[0]?.kinds, ["creature", "artifact"]);
  assert.equal(inspected.v3Attributes?.unparsedSacrifices.length, 1);
});

test("describeSacrificeActor covers all 8 PR #40 sacrifice actor variants safely", () => {
  const controller = describeSacrificeActor("controller");
  assert.equal(controller.isControllerLinkEligible, true);
  assert.equal(controller.label, "Controller");
  assert.match(controller.explanation, /controller/i);
  assert.ok(controller.badgeClass.includes("emerald"));

  const nonControllerActors = [
    "each_opponent",
    "target_opponent",
    "each_player",
    "target_player",
    "any_player",
    "opponents_only",
    "each_other",
  ] as const;

  for (const actor of nonControllerActors) {
    const described = describeSacrificeActor(actor);
    assert.equal(described.isControllerLinkEligible, false, `Expected ${actor} not to be controller-link-eligible`);
    assert.ok(described.label.length > 0, `Expected label for ${actor}`);
    assert.ok(described.badgeClass.length > 0, `Expected badgeClass for ${actor}`);
    assert.ok(described.explanation.length > 0, `Expected explanation for ${actor}`);
  }

  const oppOnly = describeSacrificeActor("opponents_only");
  assert.match(oppOnly.label, /opponent/i);
});

test("filterDecklistCards supports combos, game changers, unresolved chips, MV buckets, and searchQuery", () => {
  const solRing = makeCard("Sol Ring", "mainboard", 1, "Artifact", "{T}: Add {C}{C}.");
  const rhystic = makeCard("Rhystic Study", "mainboard", 3, "Enchantment", "Whenever an opponent casts a spell, draw a card unless that player pays {1}.");
  const hullbreaker = makeCard("Hullbreaker Horror", "mainboard", 7, "Creature — Kraken Horror", "Flash");
  const island = makeCard("Island", "mainboard", 0, "Basic Land — Island", "{T}: Add {U}.");
  const fake: ResolvedDeckCard = {
    ...makeCard("Totally Fake Card Name", "mainboard", 2, "", ""),
    resolved: false,
    match_method: "unresolved",
    name: null,
    front_face_name: null,
    oracle_id: null,
  };

  const allCards = [solRing, rhystic, hullbreaker, island, fake];
  const comboNames = new Set(["Sol Ring", "Hullbreaker Horror"]);
  const gcNames = new Set(["Sol Ring", "Rhystic Study"]);
  const baseOptions = {
    filterMode: "all" as const,
    cmcFilter: "all" as const,
    searchQuery: "",
    getBreakdown: () => undefined,
    isComboCard: (card: ResolvedDeckCard) => comboNames.has(card.input_name),
    isGameChanger: (card: ResolvedDeckCard) => gcNames.has(card.input_name),
    isUnresolvedCard: (card: ResolvedDeckCard) => !card.resolved,
  };

  assert.equal(filterDecklistCards(allCards, baseOptions).length, 5);
  assert.deepEqual(
    filterDecklistCards(allCards, { ...baseOptions, filterMode: "combos" }).map((c) => c.input_name),
    ["Sol Ring", "Hullbreaker Horror"],
  );
  assert.deepEqual(
    filterDecklistCards(allCards, { ...baseOptions, filterMode: "game_changers" }).map((c) => c.input_name),
    ["Sol Ring", "Rhystic Study"],
  );
  assert.deepEqual(
    filterDecklistCards(allCards, { ...baseOptions, filterMode: "unresolved" }).map((c) => c.input_name),
    ["Totally Fake Card Name"],
  );

  assert.deepEqual(
    filterDecklistCards(allCards, { ...baseOptions, cmcFilter: "0-1" }).map((c) => c.input_name),
    ["Sol Ring"],
  );
  assert.deepEqual(
    filterDecklistCards(allCards, { ...baseOptions, cmcFilter: "3" }).map((c) => c.input_name),
    ["Rhystic Study"],
  );
  assert.deepEqual(
    filterDecklistCards(allCards, { ...baseOptions, cmcFilter: "6+" }).map((c) => c.input_name),
    ["Hullbreaker Horror"],
  );
  assert.deepEqual(
    filterDecklistCards(allCards, { ...baseOptions, cmcFilter: "lands" }).map((c) => c.input_name),
    ["Island"],
  );

  assert.deepEqual(
    filterDecklistCards(allCards, { ...baseOptions, searchQuery: "krak" }).map((c) => c.input_name),
    ["Hullbreaker Horror"],
  );
});
