import type { AnalyzeSourceType, DeckAnalyzeResponse } from "../types/api.ts";

export const HISTORY_STORAGE_KEY = "mtgranking.deck_history.v1";
export const MAX_HISTORY_SNAPSHOTS = 50;
export const ESTIMATED_LOCAL_STORAGE_LIMIT_BYTES = 5 * 1024 * 1024;

export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

export interface HistoryStorageUsage {
  bytesUsed: number;
  kilobytesUsed: number;
  estimatedLimitBytes: number;
  percentUsed: number;
  snapshotCount: number;
  maxSnapshots: number;
  warningLevel: "ok" | "warn" | "high";
}

export interface DeckSnapshot {
  id: string;
  savedAt: string;
  deckName: string;
  versionName: string;
  notes: string;
  deckHash: string;
  sourceType: AnalyzeSourceType;
  sourceUrl: string | null;
  engineVersion: string | null;
  formulaVersion?: string | null;
  decklistText: string;
  response: DeckAnalyzeResponse;
}

export interface SaveSnapshotInput {
  deckName?: string;
  versionName?: string;
  notes?: string;
  engineVersion: string | null;
  formulaVersion?: string | null;
  decklistText?: string | null;
  response: DeckAnalyzeResponse;
}

export interface SnapshotExportBundle {
  format: "mtgranking-history";
  schemaVersion: 1;
  exportedAt: string;
  snapshots: DeckSnapshot[];
}

export interface SnapshotImportResult {
  imported: DeckSnapshot[];
  skippedCount: number;
}

function getDefaultStorage(): StorageLike | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

export function reconstructDecklistText(data: DeckAnalyzeResponse): string {
  const lines: string[] = [];
  if (data.commanders.length > 0) {
    lines.push("COMMANDER:");
    for (const card of data.commanders) {
      lines.push(`${card.quantity} ${card.name ?? card.input_name}`);
    }
    lines.push("");
  }
  lines.push("Deck");
  for (const card of data.mainboard) {
    lines.push(`${card.quantity} ${card.name ?? card.input_name}`);
  }
  return lines.join("\n").trim();
}

export function deriveDefaultDeckName(data: DeckAnalyzeResponse): string {
  if (data.deck_name && data.deck_name.trim()) {
    return data.deck_name.trim();
  }
  if (data.commanders.length > 0) {
    return data.commanders.map((c) => c.name ?? c.input_name).join(" & ");
  }
  return "Untitled Commander Deck";
}

export function getSnapshotCommanderKey(data: DeckAnalyzeResponse): string {
  if (data.commanders.length === 0) return "no-commander";
  return data.commanders
    .map((c) => (c.name ?? c.input_name).trim().toLowerCase())
    .sort()
    .join(" // ");
}

export function suggestNextVersionName(
  snapshots: DeckSnapshot[],
  deckName: string,
  commanderKey: string,
): string {
  const matching = snapshots.filter(
    (s) =>
      s.deckName.trim().toLowerCase() === deckName.trim().toLowerCase() ||
      getSnapshotCommanderKey(s.response) === commanderKey,
  );
  return `v${matching.length + 1}`;
}

function isValidSnapshotCandidate(value: unknown): value is DeckSnapshot {
  if (!value || typeof value !== "object") return false;
  const candidate = value as Partial<DeckSnapshot>;
  if (
    typeof candidate.id !== "string" ||
    !candidate.id.trim() ||
    typeof candidate.savedAt !== "string" ||
    typeof candidate.deckName !== "string" ||
    typeof candidate.versionName !== "string" ||
    typeof candidate.deckHash !== "string" ||
    !candidate.response ||
    typeof candidate.response !== "object"
  ) {
    return false;
  }

  const resp = candidate.response as Partial<DeckAnalyzeResponse>;
  return (
    Boolean(resp.analysis) &&
    typeof resp.analysis === "object" &&
    typeof resp.analysis?.power_rating === "number" &&
    Boolean(resp.legality) &&
    Array.isArray(resp.commanders) &&
    Array.isArray(resp.mainboard)
  );
}

function createSnapshotId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `snap_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 9)}`;
}

function writeSnapshots(snapshots: DeckSnapshot[], storage: StorageLike): void {
  try {
    storage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(snapshots));
  } catch (err) {
    const message = err instanceof Error ? err.message : "";
    if (
      message.toLowerCase().includes("quota") ||
      (err instanceof DOMException && err.name === "QuotaExceededError")
    ) {
      throw new Error(
        "Browser localStorage quota exceeded. Export your JSON backup and delete older snapshots before saving.",
      );
    }
    throw new Error("Unable to persist deck snapshots to browser localStorage.");
  }
}

export function loadSnapshots(storage: StorageLike | null = getDefaultStorage()): DeckSnapshot[] {
  if (!storage) return [];
  try {
    const raw = storage.getItem(HISTORY_STORAGE_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed
      .filter(isValidSnapshotCandidate)
      .sort((a, b) => b.savedAt.localeCompare(a.savedAt));
  } catch {
    return [];
  }
}

export function estimateHistoryStorageUsage(
  storage: StorageLike | null = getDefaultStorage(),
): HistoryStorageUsage {
  if (!storage) {
    return {
      bytesUsed: 0,
      kilobytesUsed: 0,
      estimatedLimitBytes: ESTIMATED_LOCAL_STORAGE_LIMIT_BYTES,
      percentUsed: 0,
      snapshotCount: 0,
      maxSnapshots: MAX_HISTORY_SNAPSHOTS,
      warningLevel: "ok",
    };
  }

  let raw = "";
  try {
    raw = storage.getItem(HISTORY_STORAGE_KEY) ?? "";
  } catch {
    raw = "";
  }
  const bytesUsed = raw ? new TextEncoder().encode(raw).length : 0;
  const kilobytesUsed = Number((bytesUsed / 1024).toFixed(1));
  const percentUsed = Math.min(
    100,
    Number(((bytesUsed / ESTIMATED_LOCAL_STORAGE_LIMIT_BYTES) * 100).toFixed(1)),
  );
  const snapshotCount = loadSnapshots(storage).length;
  const warningLevel: HistoryStorageUsage["warningLevel"] =
    percentUsed >= 85 || snapshotCount >= MAX_HISTORY_SNAPSHOTS - 2
      ? "high"
      : percentUsed >= 65 || snapshotCount >= Math.floor(MAX_HISTORY_SNAPSHOTS * 0.8)
        ? "warn"
        : "ok";

  return {
    bytesUsed,
    kilobytesUsed,
    estimatedLimitBytes: ESTIMATED_LOCAL_STORAGE_LIMIT_BYTES,
    percentUsed,
    snapshotCount,
    maxSnapshots: MAX_HISTORY_SNAPSHOTS,
    warningLevel,
  };
}

export function saveSnapshot(
  input: SaveSnapshotInput,
  storage: StorageLike | null = getDefaultStorage(),
): { snapshot: DeckSnapshot; snapshots: DeckSnapshot[]; trimmedOldest: boolean } {
  if (!storage) {
    throw new Error("Local storage is unavailable in this browser context.");
  }
  const existing = loadSnapshots(storage);
  const deckName = input.deckName?.trim() || deriveDefaultDeckName(input.response);
  const commanderKey = getSnapshotCommanderKey(input.response);
  const versionName =
    input.versionName?.trim() || suggestNextVersionName(existing, deckName, commanderKey);
  const decklistText =
    input.decklistText && input.decklistText.trim()
      ? input.decklistText.trim()
      : reconstructDecklistText(input.response);

  const snapshot: DeckSnapshot = {
    id: createSnapshotId(),
    savedAt: new Date().toISOString(),
    deckName,
    versionName,
    notes: input.notes?.trim() ?? "",
    deckHash: input.response.deck_hash,
    sourceType: input.response.source_type,
    sourceUrl: input.response.source_url,
    engineVersion: input.response.engine_version ?? input.engineVersion,
    formulaVersion: input.formulaVersion ?? input.response.formula_version ?? null,
    decklistText,
    response: input.response,
  };

  const next = [snapshot, ...existing];
  const trimmedOldest = next.length > MAX_HISTORY_SNAPSHOTS;
  const bounded = next.slice(0, MAX_HISTORY_SNAPSHOTS);
  writeSnapshots(bounded, storage);
  return { snapshot, snapshots: bounded, trimmedOldest };
}

export function updateSnapshotMeta(
  id: string,
  updates: { deckName?: string; versionName?: string; notes?: string },
  storage: StorageLike | null = getDefaultStorage(),
): DeckSnapshot[] {
  if (!storage) return [];
  const existing = loadSnapshots(storage);
  const next = existing.map((item) => {
    if (item.id !== id) return item;
    return {
      ...item,
      deckName: updates.deckName !== undefined ? updates.deckName.trim() || item.deckName : item.deckName,
      versionName:
        updates.versionName !== undefined
          ? updates.versionName.trim() || item.versionName
          : item.versionName,
      notes: updates.notes !== undefined ? updates.notes.trim() : item.notes,
    };
  });
  writeSnapshots(next, storage);
  return next;
}

export function deleteSnapshot(
  id: string,
  storage: StorageLike | null = getDefaultStorage(),
): DeckSnapshot[] {
  if (!storage) return [];
  const existing = loadSnapshots(storage);
  const next = existing.filter((item) => item.id !== id);
  writeSnapshots(next, storage);
  return next;
}

export function clearAllSnapshots(storage: StorageLike | null = getDefaultStorage()): DeckSnapshot[] {
  if (!storage) return [];
  storage.removeItem(HISTORY_STORAGE_KEY);
  return [];
}

export function exportSnapshotsJson(snapshots: DeckSnapshot[]): string {
  const bundle: SnapshotExportBundle = {
    format: "mtgranking-history",
    schemaVersion: 1,
    exportedAt: new Date().toISOString(),
    snapshots,
  };
  return JSON.stringify(bundle, null, 2);
}

export function parseImportedSnapshotsJson(
  rawJson: string,
  existingSnapshots: DeckSnapshot[] = [],
): SnapshotImportResult {
  let parsed: unknown;
  try {
    parsed = JSON.parse(rawJson);
  } catch {
    throw new Error("Invalid JSON file: could not parse snapshot backup.");
  }

  let candidates: unknown[] = [];
  if (Array.isArray(parsed)) {
    candidates = parsed;
  } else if (parsed && typeof parsed === "object") {
    const obj = parsed as Partial<SnapshotExportBundle>;
    if (Array.isArray(obj.snapshots)) {
      candidates = obj.snapshots;
    } else if (isValidSnapshotCandidate(parsed)) {
      candidates = [parsed];
    } else {
      throw new Error(
        "Unrecognized snapshot JSON format. Expected an MTGRanking history bundle or snapshot.",
      );
    }
  } else {
    throw new Error("Snapshot backup must be a JSON object or array.");
  }

  const seenFingerprints = new Set(
    existingSnapshots.map((s) => `${s.id}::${s.savedAt}::${s.deckHash}`),
  );
  const existingIds = new Set(existingSnapshots.map((s) => s.id));
  const imported: DeckSnapshot[] = [];
  let skippedCount = 0;

  for (const item of candidates) {
    if (!isValidSnapshotCandidate(item)) {
      skippedCount += 1;
      continue;
    }
    const fingerprint = `${item.id}::${item.savedAt}::${item.deckHash}`;
    if (seenFingerprints.has(fingerprint)) {
      skippedCount += 1;
      continue;
    }
    seenFingerprints.add(fingerprint);
    const id = existingIds.has(item.id) ? createSnapshotId() : item.id;
    existingIds.add(id);

    imported.push({
      ...item,
      id,
      notes: typeof item.notes === "string" ? item.notes : "",
      sourceUrl: item.sourceUrl ?? null,
      engineVersion: item.engineVersion ?? item.response.engine_version ?? null,
      formulaVersion: item.formulaVersion ?? item.response.formula_version ?? null,
      decklistText:
        typeof item.decklistText === "string" && item.decklistText.trim()
          ? item.decklistText
          : reconstructDecklistText(item.response),
    });
  }

  if (imported.length === 0 && skippedCount === 0) {
    throw new Error("The selected backup file contained no snapshots.");
  }

  return { imported, skippedCount };
}

export function mergeImportedSnapshots(
  imported: DeckSnapshot[],
  storage: StorageLike | null = getDefaultStorage(),
): { snapshots: DeckSnapshot[]; trimmedOldest: boolean } {
  if (!storage) {
    throw new Error("Local storage is unavailable in this browser context.");
  }
  const existing = loadSnapshots(storage);
  const merged = [...imported, ...existing].sort((a, b) => b.savedAt.localeCompare(a.savedAt));
  const trimmedOldest = merged.length > MAX_HISTORY_SNAPSHOTS;
  const bounded = merged.slice(0, MAX_HISTORY_SNAPSHOTS);
  writeSnapshots(bounded, storage);
  return { snapshots: bounded, trimmedOldest };
}
