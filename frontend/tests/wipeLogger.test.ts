import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import {
  isTransientColdStartError,
  wakeBackendWithRetry,
} from "../src/lib/backendHealth.ts";
import type { StorageLike } from "../src/lib/historyStorage.ts";
import {
  BOARDWIPE_CSV_COLUMNS,
  type WipeLogEntry,
  clearWipeLogs,
  createEmptyWipeLogEntry,
  deriveWipeDefaultsFromAnalysis,
  generateSessionId,
  loadWipeLogs,
  parseWipeLogsCsv,
  saveWipeLogs,
  serializeWipeLogsCsv,
  suggestNextGameId,
  suggestSessionSplit,
  validateWipeLogCollection,
  validateWipeLogEntry,
} from "../src/lib/wipeLogger.ts";
import type { DeckAnalyzeResponse } from "../src/types/api.ts";

class MemoryStorage implements StorageLike {
  private readonly store = new Map<string, string>();

  getItem(key: string): string | null {
    return this.store.get(key) ?? null;
  }

  setItem(key: string, value: string): void {
    this.store.set(key, value);
  }

  removeItem(key: string): void {
    this.store.delete(key);
  }
}

function makeSampleEntry(overrides: Partial<WipeLogEntry> = {}): WipeLogEntry {
  return {
    id: "entry-1",
    game_id: "G-20261216-01",
    session_id: "S-20261216-A",
    split: "dev",
    deck_id: "precon_simic",
    deck_version: "v1.0",
    commander_name: "Hakbal of the Surging Soul",
    archetype: "creature_gowide",
    pod_bracket: 3,
    seat_order: 1,
    wipe_event_num: 1,
    wipe_turn_self: 5,
    wipe_type: "creature_destroy",
    protection_outcome: "none",
    pre_wipe_established: true,
    pre_wipe_mana_sources: 5,
    pre_wipe_hand_size: 4,
    pre_wipe_creatures: 4,
    pre_wipe_nonland_engines: 1,
    pre_wipe_commander_in_play: true,
    commander_tax_after_wipe: 2,
    recovery_criterion_id: "REC-CREATURE",
    recovered: true,
    own_turns_to_recovery: 2,
    censored_reason: "none",
    notes: "Wrath hit 4 merfolk, rebuilt on turn 7",
    ...overrides,
  };
}

function makeMinimalDeckResponse(
  overrides: Partial<DeckAnalyzeResponse> = {},
): DeckAnalyzeResponse {
  return {
    source_type: "sample",
    sample_deck_id: "precon_simic",
    source_url: null,
    deck_name: "Explorers of the Deep",
    deck_hash: "abc123",
    commanders: [
      {
        input_name: "Hakbal of the Surging Soul",
        quantity: 1,
        section: "commander",
        resolved: true,
        match_method: "exact_name",
        similarity: 1,
        oracle_id: "oid-1",
        name: "Hakbal of the Surging Soul",
        front_face_name: "Hakbal of the Surging Soul",
        layout: "normal",
        mana_cost: "{2}{G}{U}",
        cmc: 4,
        type_line: "Legendary Creature — Merfolk Scout",
        oracle_text: "",
        colors: ["G", "U"],
        color_identity: ["G", "U"],
        keywords: [],
        legalities: {},
        edhrec_rank: null,
        prices: {},
        image_uris: {},
        card_faces: [],
        oracle_tags: [],
      },
    ],
    mainboard: [],
    ignored_cards: [],
    unresolved_cards: [],
    legality: {
      is_legal: true,
      total_cards: 100,
      commander_count: 1,
      mainboard_count: 99,
      color_identity: ["G", "U"],
      errors: [],
      warnings: [],
    },
    combos: {
      deck_hash: "abc123",
      cached: false,
      total_exact_combos: 0,
      total_near_combos: 0,
      commander_combo_count: 0,
      two_card_combos: [],
      three_card_combos: [],
      four_plus_card_combos: [],
      near_combos: [],
    },
    combo_warning: null,
    combos_status: "ok",
    engine_version: "0.1.0",
    formula_version: "2.0.0",
    lens_evaluation: {
      active_lenses: [],
      card_adjustments: {},
      raw_avg_cmc: 2.8,
      effective_avg_cmc: 2.8,
      enablers: [],
      payoffs: [],
      multipliers: [],
      anti_synergies: [],
      baseline_adjustments: {},
    },
    analysis: {
      deck_name: "Explorers of the Deep",
      power_rating: 5.6,
      deckbuilding_score: 76,
      official_bracket: {
        ruleset_version: "2026-12",
        official_bracket: 2,
        bracket_name: "Core",
        allowed_in_bracket_1: false,
        game_changer_count: 0,
        permanent_fast_mana_count: 0,
        game_changers: [],
        two_card_combo_ids: [],
        mass_land_denial_cards: [],
        extra_turn_cards: [],
        multi_extra_turn_intent: false,
        reasons: [],
        downgrade_suggestions: [],
      },
      effective_bracket: 3,
      effective_bracket_name: "Upgraded",
      mismatch_alert: {
        has_mismatch: false,
        direction: "aligned",
        headline: "",
        explanation: "",
      },
      active_lenses: [],
      raw_avg_cmc: 2.8,
      effective_avg_cmc: 2.8,
      pillars: [],
      mana_curve: [],
      color_fixing: [],
      untapped_land_ratio: 0.7,
      total_lands: 37,
      role_counts: {},
      anti_synergies: [],
      top_synergy_cards: [],
      card_breakdowns: [],
      improvements: [],
      used_simulation: true,
    },
    simulation: null,
    simulation_warning: null,
    ...overrides,
  };
}

test("cold-start retry helper distinguishes transient errors and recovers on later probes", async () => {
  assert.equal(isTransientColdStartError(new TypeError("Failed to fetch")), true);
  assert.equal(isTransientColdStartError({ status: 503 }), true);
  assert.equal(isTransientColdStartError({ status: 502 }), true);
  assert.equal(isTransientColdStartError({ status: 504 }), true);
  assert.equal(isTransientColdStartError({ status: 400 }), false);
  assert.equal(
    isTransientColdStartError({ status: 502, detail: { code: "MOXFIELD_CLOUDFLARE_BLOCKED" } }),
    false,
  );

  let attempts = 0;
  const retryNotifications: number[] = [];
  const result = await wakeBackendWithRetry(
    async () => {
      attempts += 1;
      if (attempts < 3) {
        throw new TypeError("NetworkError");
      }
      return { status: "ok" };
    },
    {
      delaysMs: [10, 10, 10],
      sleep: async () => undefined,
      onAttempt: (info) => retryNotifications.push(info.attempt),
    },
  );
  assert.deepEqual(result, { status: "ok" });
  assert.equal(attempts, 3);
  assert.deepEqual(retryNotifications, [2, 3]);

  let fastFailCount = 0;
  await assert.rejects(
    () =>
      wakeBackendWithRetry(
        async () => {
          fastFailCount += 1;
          throw { status: 400, message: "Bad request" };
        },
        {
          delaysMs: [10, 10],
          sleep: async () => undefined,
        },
      ),
    (err: unknown) => (err as { status: number }).status === 400,
  );
  assert.equal(fastFailCount, 1);

  const ac = new AbortController();
  ac.abort();
  await assert.rejects(
    () =>
      wakeBackendWithRetry(async () => "never", {
        signal: ac.signal,
      }),
    (err: unknown) => err instanceof DOMException && err.name === "AbortError",
  );
});

test("BOARDWIPE_CSV_COLUMNS matches committed boardwipe_recovery_log_template.csv header byte-for-byte", () => {
  const thisDir = dirname(fileURLToPath(import.meta.url));
  const templatePath = resolve(
    thisDir,
    "../../docs/validation/boardwipe_recovery_log_template.csv",
  );
  const firstLine = readFileSync(templatePath, "utf8").split(/\r?\n/)[0].trim();
  assert.equal(BOARDWIPE_CSV_COLUMNS.join(","), firstLine);
});

test("session split assignment, ID helpers, and deck defaults are deterministic", () => {
  const fixedDate = new Date(2026, 11, 16);
  assert.equal(generateSessionId(fixedDate), "S-20261216-A");

  const splitA = suggestSessionSplit("S-20261216-A");
  assert.equal(suggestSessionSplit("s-20261216-a"), splitA);
  assert.ok(splitA === "dev" || splitA === "holdout");

  const existing = [
    makeSampleEntry({ game_id: "G-20261216-01" }),
    makeSampleEntry({ id: "e2", game_id: "G-20261216-03", wipe_event_num: 1 }),
  ];
  assert.equal(suggestNextGameId(existing, fixedDate), "G-20261216-04");

  const simicDefaults = deriveWipeDefaultsFromAnalysis(
    makeMinimalDeckResponse({
      analysis: {
        ...makeMinimalDeckResponse().analysis,
        active_lenses: [
          {
            lens_type: "POLYMORPH_CHEAT_LENS",
            display_name: "Polymorph / Cheat",
            source: "rule_detector",
            confidence: 0.85,
            commanders_matched: ["Hakbal of the Surging Soul"],
            activation_reasons: [],
            rule_modifiers: [],
            config: {},
          },
        ],
      },
    }),
  );
  assert.equal(simicDefaults.deck_id, "precon_simic");
  assert.equal(simicDefaults.commander_name, "Hakbal of the Surging Soul");
  assert.equal(simicDefaults.pod_bracket, 3);
  assert.equal(simicDefaults.archetype, "creature_gowide");

  const polyDeck = makeMinimalDeckResponse({
    sample_deck_id: "jace_polymorph",
    analysis: {
      ...makeMinimalDeckResponse().analysis,
      active_lenses: [
        {
          lens_type: "POLYMORPH_CHEAT_LENS",
          display_name: "Polymorph",
          source: "rule_detector",
          confidence: 0.9,
          commanders_matched: ["Jace"],
          activation_reasons: [],
          rule_modifiers: [],
          config: {},
        },
      ],
    },
  });
  assert.equal(deriveWipeDefaultsFromAnalysis(polyDeck).archetype, "polymorph_cheat");

  const blank = createEmptyWipeLogEntry([], makeMinimalDeckResponse());
  assert.equal(blank.recovery_criterion_id, "REC-CREATURE");
});

test("validateWipeLogEntry and validateWipeLogCollection enforce all CSV and split invariants", () => {
  const valid = makeSampleEntry();
  const ok = validateWipeLogEntry(valid, []);
  assert.equal(ok.valid, true);
  assert.equal(ok.errors.length, 0);
  assert.equal(ok.warnings.length, 0);

  const taxWarn = validateWipeLogEntry(makeSampleEntry({ commander_tax_after_wipe: 0 }), []);
  assert.equal(taxWarn.valid, true);
  assert.equal(taxWarn.warnings.length, 1);

  const broken = makeSampleEntry({
    game_id: "",
    pod_bracket: 6,
    seat_order: 5,
    commander_tax_after_wipe: 3,
    recovery_criterion_id: "REC-NONCREATURE",
    recovered: false,
    own_turns_to_recovery: 2,
    censored_reason: "none",
  });
  const bad = validateWipeLogEntry(broken, []);
  assert.equal(bad.valid, false);
  const joined = bad.errors.join("\n");
  assert.match(joined, /game_id/);
  assert.match(joined, /pod_bracket/);
  assert.match(joined, /seat_order/);
  assert.match(joined, /even integer/);
  assert.match(joined, /mismatches archetype/);
  assert.match(joined, /empty own_turns_to_recovery/);
  assert.match(joined, /non-'none' censored_reason/);

  const duplicateCheck = validateWipeLogCollection([
    makeSampleEntry({ id: "1", game_id: "G-1", session_id: "S-1", split: "dev", wipe_event_num: 1 }),
    makeSampleEntry({
      id: "2",
      game_id: "G-1",
      session_id: "S-1",
      split: "holdout",
      wipe_event_num: 1,
    }),
  ]);
  assert.equal(duplicateCheck.valid, false);
  const dupErrors = duplicateCheck.errors.join("\n");
  assert.match(dupErrors, /duplicate/);
  assert.match(dupErrors, /session_id 'S-1'/);
  assert.match(dupErrors, /game_id 'G-1'/);
});

test("CSV serializer/parser round-trips quoted fields and enforces split exports + localStorage", () => {
  const devEntry = makeSampleEntry({
    id: "1",
    game_id: "G-20261216-01",
    session_id: "S-DEV",
    split: "dev",
    commander_name: "Hakbal, Master Explorer",
    notes: 'Used "Heroic Intervention", saved board',
  });
  const holdoutEntry = makeSampleEntry({
    id: "2",
    game_id: "G-20261216-02",
    session_id: "S-HOLD",
    split: "holdout",
    recovered: false,
    own_turns_to_recovery: null,
    censored_reason: "wipe_cascade",
    notes: "",
  });

  const devOnlyCsv = serializeWipeLogsCsv([devEntry, holdoutEntry], "dev");
  const devParsed = parseWipeLogsCsv(devOnlyCsv);
  assert.equal(devParsed.errors.length, 0);
  assert.equal(devParsed.entries.length, 1);
  assert.equal(devParsed.entries[0].commander_name, "Hakbal, Master Explorer");
  assert.equal(devParsed.entries[0].notes, 'Used "Heroic Intervention", saved board');

  const allCsv = serializeWipeLogsCsv([devEntry, holdoutEntry], "all");
  const allParsed = parseWipeLogsCsv(allCsv);
  assert.equal(allParsed.errors.length, 0);
  assert.equal(allParsed.entries.length, 2);
  assert.equal(allParsed.entries[1].split, "holdout");
  assert.equal(allParsed.entries[1].recovered, false);
  assert.equal(allParsed.entries[1].own_turns_to_recovery, null);
  assert.equal(allParsed.entries[1].censored_reason, "wipe_cascade");

  const storage = new MemoryStorage();
  saveWipeLogs([devEntry, holdoutEntry], storage);
  assert.equal(loadWipeLogs(storage).length, 2);
  clearWipeLogs(storage);
  assert.equal(loadWipeLogs(storage).length, 0);
});
