import type { StorageLike } from "./historyStorage.ts";
import type { DeckAnalyzeResponse } from "../types/api.ts";

export const WIPE_LOGS_STORAGE_KEY = "mtgranking.boardwipeLogs.v1";

export const BOARDWIPE_CSV_COLUMNS = [
  "game_id",
  "session_id",
  "split",
  "deck_id",
  "deck_version",
  "commander_name",
  "archetype",
  "pod_bracket",
  "seat_order",
  "wipe_event_num",
  "wipe_turn_self",
  "wipe_type",
  "protection_outcome",
  "pre_wipe_established",
  "pre_wipe_mana_sources",
  "pre_wipe_hand_size",
  "pre_wipe_creatures",
  "pre_wipe_nonland_engines",
  "pre_wipe_commander_in_play",
  "commander_tax_after_wipe",
  "recovery_criterion_id",
  "recovered",
  "own_turns_to_recovery",
  "censored_reason",
  "notes",
] as const;

export type WipeSplit = "dev" | "holdout";

export type WipeArchetype =
  | "creature_gowide"
  | "polymorph_cheat"
  | "noncreature_engine"
  | "big_mana_ramp"
  | "graveyard_recursion";

export type RecoveryCriterionId =
  | "REC-CREATURE"
  | "REC-POLYMORPH"
  | "REC-NONCREATURE"
  | "REC-RAMP"
  | "REC-GRAVEYARD";

export type WipeType =
  | "creature_destroy"
  | "creature_exile"
  | "creature_damage_neg"
  | "nonland_wipe"
  | "artifact_enchant_wipe"
  | "mass_bounce";

export type ProtectionOutcome =
  | "none"
  | "countered"
  | "saved_board"
  | "saved_commander"
  | "regenerated_or_phase";

export type CensoredReason =
  | "none"
  | "player_eliminated"
  | "pod_ended"
  | "wipe_cascade"
  | "horizon_reached";

export interface WipeArchetypeMeta {
  criterionId: RecoveryCriterionId;
  label: string;
  threshold: string;
}

export const WIPE_ARCHETYPES: Record<WipeArchetype, WipeArchetypeMeta> = {
  creature_gowide: {
    criterionId: "REC-CREATURE",
    label: "Creature Combat / Go-Wide",
    threshold:
      "At least 2 non-mana attacking creatures (or commander + 1 threat/lord) AND total printed board power >= 6 (or active combat/token engine).",
  },
  polymorph_cheat: {
    criterionId: "REC-POLYMORPH",
    label: "Polymorph / Cheat-into-Play",
    threshold:
      "At least 1 cheated/cast high-CMC payoff (MV >= 6) on board OR commander/Polymorph enabler live alongside >= 1 token/fodder creature.",
  },
  noncreature_engine: {
    criterionId: "REC-NONCREATURE",
    label: "Noncreature Value / Spellslinger",
    threshold:
      "At least 1 active card-advantage or wincon engine on board PLUS enough mana to cast an interactive/engine spell (>= 2 cards or active draw trigger).",
  },
  big_mana_ramp: {
    criterionId: "REC-RAMP",
    label: "Landfall / Big-Mana Ramp",
    threshold:
      "Commander OR primary ramp/landfall payoff (MV >= 5) established on board backed by >= 6 mana sources.",
  },
  graveyard_recursion: {
    criterionId: "REC-GRAVEYARD",
    label: "Graveyard Engine / Aristocrats",
    threshold:
      "Recursion commander/engine active on board AND at least 1 creature/permanent returned from graveyard (or >= 2 engine pieces deployed).",
  },
};

export const WIPE_TYPES: ReadonlyArray<{ value: WipeType; label: string; hitsCommander: boolean }> = [
  { value: "creature_destroy", label: "Creature Destroy (Wrath / Blasphemous Act)", hitsCommander: true },
  { value: "creature_exile", label: "Creature Exile (Farewell creatures / Sunfall)", hitsCommander: true },
  { value: "creature_damage_neg", label: "Damage / -X/-X (Toxic Deluge / Meat Hook)", hitsCommander: true },
  { value: "nonland_wipe", label: "All Nonland Wipe (Farewell / Planar Cleansing)", hitsCommander: true },
  { value: "artifact_enchant_wipe", label: "Artifact / Enchantment Sweep (Vandalblast / Austere)", hitsCommander: false },
  { value: "mass_bounce", label: "Mass Bounce (Cyclonic Rift / Evacuation)", hitsCommander: false },
];

export const PROTECTION_OUTCOMES: ReadonlyArray<{ value: ProtectionOutcome; label: string }> = [
  { value: "none", label: "None (wipe resolved cleanly)" },
  { value: "countered", label: "Countered (stack interaction)" },
  { value: "saved_board", label: "Saved whole board (Heroic Intervention / Teferi's)" },
  { value: "saved_commander", label: "Saved commander only" },
  { value: "regenerated_or_phase", label: "Regenerated / Phased out" },
];

export const CENSORED_REASONS: ReadonlyArray<{ value: CensoredReason; label: string }> = [
  { value: "none", label: "None (recovered)" },
  { value: "player_eliminated", label: "Player eliminated before recovering" },
  { value: "pod_ended", label: "Game / pod ended first" },
  { value: "wipe_cascade", label: "Another boardwipe hit before recovery" },
  { value: "horizon_reached", label: "Turn horizon reached (6+ turns)" },
];

export interface WipeLogEntry {
  id: string;
  game_id: string;
  session_id: string;
  split: WipeSplit;
  deck_id: string;
  deck_version: string;
  commander_name: string;
  archetype: WipeArchetype;
  pod_bracket: number;
  seat_order: number;
  wipe_event_num: number;
  wipe_turn_self: number;
  wipe_type: WipeType;
  protection_outcome: ProtectionOutcome;
  pre_wipe_established: boolean;
  pre_wipe_mana_sources: number;
  pre_wipe_hand_size: number;
  pre_wipe_creatures: number;
  pre_wipe_nonland_engines: number;
  pre_wipe_commander_in_play: boolean;
  commander_tax_after_wipe: number;
  recovery_criterion_id: RecoveryCriterionId;
  recovered: boolean;
  own_turns_to_recovery: number | null;
  censored_reason: CensoredReason;
  notes: string;
}

export interface WipeValidationReport {
  valid: boolean;
  errors: string[];
  warnings: string[];
}

const VALID_SPLITS = new Set<string>(["dev", "holdout"]);
const VALID_WIPE_TYPES = new Set<string>(WIPE_TYPES.map((w) => w.value));
const COMMANDER_HITTING_WIPES = new Set<string>(
  WIPE_TYPES.filter((w) => w.hitsCommander).map((w) => w.value),
);
const VALID_PROTECTION = new Set<string>(PROTECTION_OUTCOMES.map((p) => p.value));
const VALID_CENSORED = new Set<string>(CENSORED_REASONS.map((c) => c.value));

function formatDateYyyyMmDd(date: Date): string {
  const yyyy = date.getFullYear();
  const mm = String(date.getMonth() + 1).padStart(2, "0");
  const dd = String(date.getDate()).padStart(2, "0");
  return `${yyyy}${mm}${dd}`;
}

export function generateSessionId(date: Date = new Date()): string {
  return `S-${formatDateYyyyMmDd(date)}-A`;
}

export function suggestNextGameId(entries: WipeLogEntry[], date: Date = new Date()): string {
  const stamp = formatDateYyyyMmDd(date);
  const pattern = new RegExp(`^G-${stamp}-(\\d+)$`);
  let maxSeq = 0;
  for (const entry of entries) {
    const match = pattern.exec(entry.game_id.trim());
    if (match) {
      maxSeq = Math.max(maxSeq, Number(match[1]));
    }
  }
  return `G-${stamp}-${String(maxSeq + 1).padStart(2, "0")}`;
}

export function suggestSessionSplit(sessionId: string): WipeSplit {
  const normalized = sessionId.trim().toLowerCase();
  if (!normalized) {
    return "dev";
  }
  // Deterministic FNV-1a 32-bit hash assigning ~60% of sessions to dev and ~40% to holdout.
  let hash = 0x811c9dc5;
  for (let i = 0; i < normalized.length; i += 1) {
    hash ^= normalized.charCodeAt(i);
    hash = Math.imul(hash, 0x01000193) >>> 0;
  }
  return hash % 10 < 6 ? "dev" : "holdout";
}

function slugifyDeckId(raw: string): string {
  const slug = raw
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
  return slug || "custom_deck";
}

export function deriveWipeDefaultsFromAnalysis(data: DeckAnalyzeResponse): {
  deck_id: string;
  commander_name: string;
  pod_bracket: number;
  archetype: WipeArchetype;
} {
  const commanderName =
    data.commanders
      .map((c) => c.name || c.input_name)
      .filter(Boolean)
      .join(" / ") || "Unknown Commander";

  const deckId =
    data.sample_deck_id?.trim() ||
    slugifyDeckId(data.deck_name || data.analysis.deck_name || commanderName);

  const rawBracket =
    data.analysis.effective_bracket || data.analysis.official_bracket.official_bracket || 3;
  const podBracket = Math.max(1, Math.min(5, Math.round(rawBracket)));

  const lensTokens = data.analysis.active_lenses.map((l) => l.lens_type.toUpperCase());
  const strategyTokens = (data.intelligence?.strategies ?? []).map((s) =>
    s.archetype.toUpperCase(),
  );
  const allTokens = [...lensTokens, ...strategyTokens];

  const normalizedSample = data.sample_deck_id?.trim().toLowerCase() ?? "";
  let archetype: WipeArchetype = "noncreature_engine";
  if (normalizedSample.startsWith("precon_simic")) {
    archetype = "creature_gowide";
  } else if (normalizedSample.startsWith("jace_polymorph")) {
    archetype = "polymorph_cheat";
  } else if (normalizedSample.startsWith("cedh_blue_farm")) {
    archetype = "noncreature_engine";
  } else if (allTokens.some((t) => t.includes("GRAVEYARD"))) {
    archetype = "graveyard_recursion";
  } else if (
    strategyTokens.some(
      (t) => t.includes("TRIBAL") || t.includes("KINDRED") || t.includes("GO_WIDE"),
    )
  ) {
    archetype = "creature_gowide";
  } else if (allTokens.some((t) => t.includes("POLYMORPH"))) {
    archetype = "polymorph_cheat";
  } else if (allTokens.some((t) => t.includes("BIG_MANA") || t.includes("LANDFALL") || t === "RAMP")) {
    archetype = "big_mana_ramp";
  } else if (
    allTokens.some(
      (t) =>
        t.includes("CREATURE_COMBAT") ||
        t.includes("TOKEN"),
    ) ||
    deckId.includes("simic")
  ) {
    archetype = "creature_gowide";
  }

  return {
    deck_id: deckId,
    commander_name: commanderName,
    pod_bracket: podBracket,
    archetype,
  };
}

export function createEmptyWipeLogEntry(
  existingEntries: WipeLogEntry[] = [],
  activeDeck?: DeckAnalyzeResponse | null,
): WipeLogEntry {
  const sessionId = existingEntries[0]?.session_id || generateSessionId();
  const existingSessionRow = existingEntries.find(
    (e) => e.session_id.trim() === sessionId.trim(),
  );
  const split = existingSessionRow ? existingSessionRow.split : suggestSessionSplit(sessionId);
  const defaults = activeDeck
    ? deriveWipeDefaultsFromAnalysis(activeDeck)
    : {
        deck_id: "custom_deck",
        commander_name: "",
        pod_bracket: 3,
        archetype: "creature_gowide" as WipeArchetype,
      };

  return {
    id:
      typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
        ? crypto.randomUUID()
        : `wipe-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    game_id: suggestNextGameId(existingEntries),
    session_id: sessionId,
    split,
    deck_id: defaults.deck_id,
    deck_version: "v1.0",
    commander_name: defaults.commander_name,
    archetype: defaults.archetype,
    pod_bracket: defaults.pod_bracket,
    seat_order: 1,
    wipe_event_num: 1,
    wipe_turn_self: 5,
    wipe_type: "creature_destroy",
    protection_outcome: "none",
    pre_wipe_established: true,
    pre_wipe_mana_sources: 5,
    pre_wipe_hand_size: 4,
    pre_wipe_creatures: 3,
    pre_wipe_nonland_engines: 1,
    pre_wipe_commander_in_play: true,
    commander_tax_after_wipe: 2,
    recovery_criterion_id: WIPE_ARCHETYPES[defaults.archetype].criterionId,
    recovered: true,
    own_turns_to_recovery: 2,
    censored_reason: "none",
    notes: "",
  };
}

function isNonNegativeInt(val: number | null | undefined): val is number {
  return typeof val === "number" && Number.isInteger(val) && val >= 0;
}

export function validateWipeLogEntry(
  entry: WipeLogEntry,
  existingEntries: WipeLogEntry[] = [],
  rowLabel = "Entry",
): WipeValidationReport {
  const errors: string[] = [];
  const warnings: string[] = [];

  for (const [key, val] of [
    ["game_id", entry.game_id],
    ["session_id", entry.session_id],
    ["deck_id", entry.deck_id],
    ["deck_version", entry.deck_version],
    ["commander_name", entry.commander_name],
  ] as const) {
    if (!val.trim()) {
      errors.push(`${rowLabel}: missing required identifier '${key}'.`);
    }
  }

  if (!VALID_SPLITS.has(entry.split)) {
    errors.push(`${rowLabel}: invalid split '${entry.split}'.`);
  }

  const archetypeMeta = WIPE_ARCHETYPES[entry.archetype];
  if (!archetypeMeta) {
    errors.push(`${rowLabel}: invalid archetype '${entry.archetype}'.`);
  } else if (entry.recovery_criterion_id !== archetypeMeta.criterionId) {
    errors.push(
      `${rowLabel}: recovery_criterion_id '${entry.recovery_criterion_id}' mismatches archetype '${entry.archetype}' (expected '${archetypeMeta.criterionId}').`,
    );
  }

  if (!Number.isInteger(entry.pod_bracket) || entry.pod_bracket < 1 || entry.pod_bracket > 5) {
    errors.push(`${rowLabel}: pod_bracket (${entry.pod_bracket}) must be an integer 1..5.`);
  }
  if (!Number.isInteger(entry.seat_order) || entry.seat_order < 1 || entry.seat_order > 4) {
    errors.push(`${rowLabel}: seat_order (${entry.seat_order}) must be an integer 1..4.`);
  }
  if (!Number.isInteger(entry.wipe_event_num) || entry.wipe_event_num < 1) {
    errors.push(`${rowLabel}: wipe_event_num (${entry.wipe_event_num}) must be >= 1.`);
  }
  if (!Number.isInteger(entry.wipe_turn_self) || entry.wipe_turn_self < 1) {
    errors.push(`${rowLabel}: wipe_turn_self (${entry.wipe_turn_self}) must be >= 1.`);
  }

  if (!VALID_WIPE_TYPES.has(entry.wipe_type)) {
    errors.push(`${rowLabel}: invalid wipe_type '${entry.wipe_type}'.`);
  }
  if (!VALID_PROTECTION.has(entry.protection_outcome)) {
    errors.push(`${rowLabel}: invalid protection_outcome '${entry.protection_outcome}'.`);
  }
  if (!VALID_CENSORED.has(entry.censored_reason)) {
    errors.push(`${rowLabel}: invalid censored_reason '${entry.censored_reason}'.`);
  }

  for (const [fieldName, value] of [
    ["pre_wipe_mana_sources", entry.pre_wipe_mana_sources],
    ["pre_wipe_hand_size", entry.pre_wipe_hand_size],
    ["pre_wipe_creatures", entry.pre_wipe_creatures],
    ["pre_wipe_nonland_engines", entry.pre_wipe_nonland_engines],
  ] as const) {
    if (!isNonNegativeInt(value)) {
      errors.push(`${rowLabel}: ${fieldName} must be an integer >= 0.`);
    }
  }

  if (!isNonNegativeInt(entry.commander_tax_after_wipe) || entry.commander_tax_after_wipe % 2 !== 0) {
    errors.push(
      `${rowLabel}: commander_tax_after_wipe (${entry.commander_tax_after_wipe}) must be an even integer >= 0.`,
    );
  }

  if (
    entry.pre_wipe_commander_in_play &&
    entry.protection_outcome === "none" &&
    COMMANDER_HITTING_WIPES.has(entry.wipe_type) &&
    entry.commander_tax_after_wipe === 0
  ) {
    warnings.push(
      `${rowLabel}: commander was in play without protection during ${entry.wipe_type}, yet commander_tax_after_wipe=0.`,
    );
  }

  if (entry.recovered) {
    if (!isNonNegativeInt(entry.own_turns_to_recovery)) {
      errors.push(`${rowLabel}: recovered=true requires an integer own_turns_to_recovery >= 0.`);
    }
    if (entry.censored_reason !== "none") {
      errors.push(`${rowLabel}: recovered=true requires censored_reason='none'.`);
    }
  } else {
    if (entry.own_turns_to_recovery !== null) {
      errors.push(`${rowLabel}: recovered=false requires empty own_turns_to_recovery.`);
    }
    if (entry.censored_reason === "none") {
      errors.push(`${rowLabel}: recovered=false requires a non-'none' censored_reason.`);
    }
  }

  const others = existingEntries.filter((other) => other.id !== entry.id);
  const gameId = entry.game_id.trim();
  const sessionId = entry.session_id.trim();

  if (
    gameId &&
    Number.isInteger(entry.wipe_event_num) &&
    others.some((o) => o.game_id.trim() === gameId && o.wipe_event_num === entry.wipe_event_num)
  ) {
    errors.push(
      `${rowLabel}: duplicate (game_id, wipe_event_num) = (${gameId}, ${entry.wipe_event_num}).`,
    );
  }

  if (sessionId && others.some((o) => o.session_id.trim() === sessionId && o.split !== entry.split)) {
    errors.push(
      `${rowLabel}: split leakage — session_id '${sessionId}' already exists in '${
        others.find((o) => o.session_id.trim() === sessionId)?.split
      }'.`,
    );
  }

  if (gameId && others.some((o) => o.game_id.trim() === gameId && o.split !== entry.split)) {
    errors.push(
      `${rowLabel}: split leakage — game_id '${gameId}' already exists in '${
        others.find((o) => o.game_id.trim() === gameId)?.split
      }'.`,
    );
  }

  return {
    valid: errors.length === 0,
    errors,
    warnings,
  };
}

export function validateWipeLogCollection(entries: WipeLogEntry[]): WipeValidationReport {
  const errors: string[] = [];
  const warnings: string[] = [];

  for (let i = 0; i < entries.length; i += 1) {
    const res = validateWipeLogEntry(entries[i], entries.slice(0, i), `Row ${i + 2}`);
    errors.push(...res.errors);
    warnings.push(...res.warnings);
  }

  return {
    valid: errors.length === 0,
    errors,
    warnings,
  };
}

function escapeCsvCell(value: string): string {
  if (/[",\r\n]/.test(value)) {
    return `"${value.replace(/"/g, '""')}"`;
  }
  return value;
}

export function serializeWipeLogsCsv(
  entries: WipeLogEntry[],
  splitFilter: "all" | WipeSplit = "all",
): string {
  const filtered =
    splitFilter === "all" ? entries : entries.filter((entry) => entry.split === splitFilter);
  const lines = [BOARDWIPE_CSV_COLUMNS.join(",")];

  for (const entry of filtered) {
    const values: Record<(typeof BOARDWIPE_CSV_COLUMNS)[number], string> = {
      game_id: entry.game_id.trim(),
      session_id: entry.session_id.trim(),
      split: entry.split,
      deck_id: entry.deck_id.trim(),
      deck_version: entry.deck_version.trim(),
      commander_name: entry.commander_name.trim(),
      archetype: entry.archetype,
      pod_bracket: String(entry.pod_bracket),
      seat_order: String(entry.seat_order),
      wipe_event_num: String(entry.wipe_event_num),
      wipe_turn_self: String(entry.wipe_turn_self),
      wipe_type: entry.wipe_type,
      protection_outcome: entry.protection_outcome,
      pre_wipe_established: entry.pre_wipe_established ? "true" : "false",
      pre_wipe_mana_sources: String(entry.pre_wipe_mana_sources),
      pre_wipe_hand_size: String(entry.pre_wipe_hand_size),
      pre_wipe_creatures: String(entry.pre_wipe_creatures),
      pre_wipe_nonland_engines: String(entry.pre_wipe_nonland_engines),
      pre_wipe_commander_in_play: entry.pre_wipe_commander_in_play ? "true" : "false",
      commander_tax_after_wipe: String(entry.commander_tax_after_wipe),
      recovery_criterion_id: entry.recovery_criterion_id,
      recovered: entry.recovered ? "true" : "false",
      own_turns_to_recovery:
        entry.recovered && entry.own_turns_to_recovery !== null
          ? String(entry.own_turns_to_recovery)
          : "",
      censored_reason: entry.censored_reason,
      notes: entry.notes.trim(),
    };
    lines.push(BOARDWIPE_CSV_COLUMNS.map((col) => escapeCsvCell(values[col])).join(","));
  }

  return `${lines.join("\n")}\n`;
}

function parseCsvMatrix(rawText: string): string[][] {
  const text = rawText.replace(/^\uFEFF/, "");
  const rows: string[][] = [];
  let currentRow: string[] = [];
  let currentCell = "";
  let inQuotes = false;

  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (inQuotes) {
      if (ch === '"') {
        if (text[i + 1] === '"') {
          currentCell += '"';
          i += 1;
        } else {
          inQuotes = false;
        }
      } else {
        currentCell += ch;
      }
      continue;
    }

    if (ch === '"') {
      inQuotes = true;
    } else if (ch === ",") {
      currentRow.push(currentCell);
      currentCell = "";
    } else if (ch === "\r" || ch === "\n") {
      if (ch === "\r" && text[i + 1] === "\n") {
        i += 1;
      }
      currentRow.push(currentCell);
      currentCell = "";
      if (currentRow.some((cell) => cell !== "")) {
        rows.push(currentRow);
      }
      currentRow = [];
    } else {
      currentCell += ch;
    }
  }

  if (currentCell !== "" || currentRow.length > 0) {
    currentRow.push(currentCell);
    if (currentRow.some((cell) => cell !== "")) {
      rows.push(currentRow);
    }
  }

  return rows;
}

function parseStrictInt(raw: string, fieldName: string, rowNum: number, errors: string[]): number {
  const trimmed = raw.trim();
  if (!/^-?\d+$/.test(trimmed)) {
    errors.push(`Row ${rowNum}: invalid integer '${fieldName}'=${JSON.stringify(raw)}`);
    return -1;
  }
  return Number(trimmed);
}

function parseStrictBool(raw: string, fieldName: string, rowNum: number, errors: string[]): boolean {
  const lower = raw.trim().toLowerCase();
  if (lower === "true") return true;
  if (lower === "false") return false;
  errors.push(`Row ${rowNum}: invalid boolean '${fieldName}'=${JSON.stringify(raw)}`);
  return false;
}

export function parseWipeLogsCsv(csvText: string): {
  entries: WipeLogEntry[];
  errors: string[];
  warnings: string[];
} {
  const matrix = parseCsvMatrix(csvText);
  if (matrix.length === 0) {
    return { entries: [], errors: ["CSV file is empty."], warnings: [] };
  }

  const header = matrix[0].map((col) => col.trim());
  const headerMatch =
    header.length === BOARDWIPE_CSV_COLUMNS.length &&
    BOARDWIPE_CSV_COLUMNS.every((col, idx) => col === header[idx]);

  if (!headerMatch) {
    return {
      entries: [],
      errors: [
        `CSV header mismatch: expected exact 25 columns starting with ${BOARDWIPE_CSV_COLUMNS.slice(0, 4).join(", ")}.`,
      ],
      warnings: [],
    };
  }

  const entries: WipeLogEntry[] = [];
  const parseErrors: string[] = [];

  for (let r = 1; r < matrix.length; r += 1) {
    const rowNum = r + 1;
    const row = matrix[r];
    if (row.length !== BOARDWIPE_CSV_COLUMNS.length) {
      parseErrors.push(
        `Row ${rowNum}: expected ${BOARDWIPE_CSV_COLUMNS.length} columns, found ${row.length}.`,
      );
      continue;
    }

    const byCol = new Map<string, string>();
    BOARDWIPE_CSV_COLUMNS.forEach((col, idx) => byCol.set(col, (row[idx] ?? "").trim()));

    const get = (col: (typeof BOARDWIPE_CSV_COLUMNS)[number]) => byCol.get(col) ?? "";
    const recovered = parseStrictBool(get("recovered"), "recovered", rowNum, parseErrors);
    const turnsRaw = get("own_turns_to_recovery");

    const entry: WipeLogEntry = {
      id: `csv-${rowNum}-${get("game_id")}-${get("wipe_event_num")}`,
      game_id: get("game_id"),
      session_id: get("session_id"),
      split: get("split") as WipeSplit,
      deck_id: get("deck_id"),
      deck_version: get("deck_version"),
      commander_name: get("commander_name"),
      archetype: get("archetype") as WipeArchetype,
      pod_bracket: parseStrictInt(get("pod_bracket"), "pod_bracket", rowNum, parseErrors),
      seat_order: parseStrictInt(get("seat_order"), "seat_order", rowNum, parseErrors),
      wipe_event_num: parseStrictInt(get("wipe_event_num"), "wipe_event_num", rowNum, parseErrors),
      wipe_turn_self: parseStrictInt(get("wipe_turn_self"), "wipe_turn_self", rowNum, parseErrors),
      wipe_type: get("wipe_type") as WipeType,
      protection_outcome: get("protection_outcome") as ProtectionOutcome,
      pre_wipe_established: parseStrictBool(
        get("pre_wipe_established"),
        "pre_wipe_established",
        rowNum,
        parseErrors,
      ),
      pre_wipe_mana_sources: parseStrictInt(
        get("pre_wipe_mana_sources"),
        "pre_wipe_mana_sources",
        rowNum,
        parseErrors,
      ),
      pre_wipe_hand_size: parseStrictInt(
        get("pre_wipe_hand_size"),
        "pre_wipe_hand_size",
        rowNum,
        parseErrors,
      ),
      pre_wipe_creatures: parseStrictInt(
        get("pre_wipe_creatures"),
        "pre_wipe_creatures",
        rowNum,
        parseErrors,
      ),
      pre_wipe_nonland_engines: parseStrictInt(
        get("pre_wipe_nonland_engines"),
        "pre_wipe_nonland_engines",
        rowNum,
        parseErrors,
      ),
      pre_wipe_commander_in_play: parseStrictBool(
        get("pre_wipe_commander_in_play"),
        "pre_wipe_commander_in_play",
        rowNum,
        parseErrors,
      ),
      commander_tax_after_wipe: parseStrictInt(
        get("commander_tax_after_wipe"),
        "commander_tax_after_wipe",
        rowNum,
        parseErrors,
      ),
      recovery_criterion_id: get("recovery_criterion_id") as RecoveryCriterionId,
      recovered,
      own_turns_to_recovery:
        turnsRaw === ""
          ? null
          : parseStrictInt(turnsRaw, "own_turns_to_recovery", rowNum, parseErrors),
      censored_reason: get("censored_reason") as CensoredReason,
      notes: get("notes"),
    };

    entries.push(entry);
  }

  const report = validateWipeLogCollection(entries);
  const allErrors = [...parseErrors, ...report.errors];
  return {
    entries: allErrors.length === 0 ? entries : [],
    errors: allErrors,
    warnings: report.warnings,
  };
}

function getDefaultStorage(): StorageLike | null {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      return window.localStorage;
    }
  } catch {
    return null;
  }
  return null;
}

export function loadWipeLogs(storage: StorageLike | null = getDefaultStorage()): WipeLogEntry[] {
  if (!storage) return [];
  try {
    const raw = storage.getItem(WIPE_LOGS_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as WipeLogEntry[]) : [];
  } catch {
    return [];
  }
}

export function saveWipeLogs(
  entries: WipeLogEntry[],
  storage: StorageLike | null = getDefaultStorage(),
): void {
  if (!storage) return;
  storage.setItem(WIPE_LOGS_STORAGE_KEY, JSON.stringify(entries));
}

export function clearWipeLogs(storage: StorageLike | null = getDefaultStorage()): void {
  if (!storage) return;
  storage.removeItem(WIPE_LOGS_STORAGE_KEY);
}
