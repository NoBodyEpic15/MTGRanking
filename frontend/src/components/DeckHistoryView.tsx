import {
  AlertTriangle,
  Archive,
  Check,
  Clock,
  Copy,
  Download,
  Edit3,
  FileUp,
  GitCompare,
  History,
  Lock,
  Play,
  RotateCcw,
  Search,
  Trash2,
  X,
} from "lucide-react";
import { useRef, useState } from "react";

import { getBracketColors } from "../lib/cards";
import {
  type DeckSnapshot,
  estimateHistoryStorageUsage,
  exportSnapshotsJson,
  getSnapshotCommanderKey,
  reconstructDecklistText,
} from "../lib/historyStorage";

interface DeckHistoryViewProps {
  snapshots: DeckSnapshot[];
  currentEngineVersion: string | null;
  currentFormulaVersion?: string | null;
  activeSnapshotId: string | null;
  storageError?: string | null;
  onLoadSnapshot: (snapshot: DeckSnapshot) => void;
  onRestoreToEditor: (snapshot: DeckSnapshot) => void;
  onUpdateSnapshot: (
    id: string,
    updates: { deckName?: string; versionName?: string; notes?: string },
  ) => void;
  onDeleteSnapshot: (id: string) => void;
  onClearAll: () => void;
  onImportJson: (rawJson: string) => { importedCount: number; skippedCount: number };
  onCompareSnapshots?: (snapshotA: DeckSnapshot, snapshotB: DeckSnapshot) => void;
  onCompareVsActive?: (snapshot: DeckSnapshot) => void;
}

function downloadJsonFile(filename: string, content: string): void {
  const blob = new Blob([content], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

function formatSavedDate(iso: string): string {
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return iso;
  return parsed.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function DeckHistoryView({
  snapshots,
  currentEngineVersion,
  currentFormulaVersion,
  activeSnapshotId,
  storageError,
  onLoadSnapshot,
  onRestoreToEditor,
  onUpdateSnapshot,
  onDeleteSnapshot,
  onClearAll,
  onImportJson,
  onCompareSnapshots,
  onCompareVsActive,
}: DeckHistoryViewProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftDeckName, setDraftDeckName] = useState("");
  const [draftVersionName, setDraftVersionName] = useState("");
  const [draftNotes, setDraftNotes] = useState("");
  const [confirmClearAll, setConfirmClearAll] = useState(false);
  const [statusMessage, setStatusMessage] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);
  const [selectedCompareIds, setSelectedCompareIds] = useState<string[]>([]);
  const [copiedSnapshotId, setCopiedSnapshotId] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const storageUsage = estimateHistoryStorageUsage();

  const q = searchQuery.trim().toLowerCase();
  const filteredSnapshots = snapshots.filter((snap) => {
    if (!q) return true;
    const commanders = snap.response.commanders.map((c) => c.name ?? c.input_name).join(" ");
    const haystack = [
      snap.deckName,
      snap.versionName,
      snap.notes,
      snap.deckHash,
      commanders,
      snap.engineVersion ?? "",
      snap.formulaVersion ?? snap.response.formula_version ?? "",
    ]
      .join(" ")
      .toLowerCase();
    return haystack.includes(q);
  });

  // Group multi-version lineages by commander pairing so users see progression cleanly.
  const lineageGroups = new Map<string, DeckSnapshot[]>();
  for (const snap of filteredSnapshots) {
    const key = getSnapshotCommanderKey(snap.response);
    const list = lineageGroups.get(key) ?? [];
    list.push(snap);
    lineageGroups.set(key, list);
  }
  const multiVersionLineages = Array.from(lineageGroups.entries())
    .filter(([, group]) => group.length >= 2)
    .map(([key, group]) => ({
      key,
      commanderLabel:
        group[0].response.commanders.map((c) => c.name ?? c.input_name).join(" & ") ||
        group[0].deckName,
      versions: [...group].sort((a, b) => a.savedAt.localeCompare(b.savedAt)),
    }));

  function beginEdit(snap: DeckSnapshot) {
    setEditingId(snap.id);
    setDraftDeckName(snap.deckName);
    setDraftVersionName(snap.versionName);
    setDraftNotes(snap.notes);
  }

  function saveEdit(id: string) {
    onUpdateSnapshot(id, {
      deckName: draftDeckName,
      versionName: draftVersionName,
      notes: draftNotes,
    });
    setEditingId(null);
  }

  function handleExportAll() {
    if (snapshots.length === 0) return;
    const dateStamp = new Date().toISOString().slice(0, 10);
    downloadJsonFile(`mtgranking-history-${dateStamp}.json`, exportSnapshotsJson(snapshots));
    setStatusMessage({
      type: "success",
      text: `Exported ${snapshots.length} local deck snapshot${snapshots.length === 1 ? "" : "s"} to JSON.`,
    });
  }

  function handleExportSingle(snap: DeckSnapshot) {
    const safeName = snap.deckName.toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 40) || "deck";
    const safeVer = snap.versionName.toLowerCase().replace(/[^a-z0-9]+/g, "-") || "v1";
    downloadJsonFile(`mtgranking-${safeName}-${safeVer}.json`, exportSnapshotsJson([snap]));
  }

  async function handleCopyDecklist(snap: DeckSnapshot) {
    const text = snap.decklistText?.trim() || reconstructDecklistText(snap.response);
    try {
      await navigator.clipboard.writeText(text);
      setCopiedSnapshotId(snap.id);
      window.setTimeout(() => {
        setCopiedSnapshotId((current) => (current === snap.id ? null : current));
      }, 2000);
    } catch {
      setStatusMessage({
        type: "error",
        text: "Clipboard access failed. Use Restore List to copy or export JSON instead.",
      });
    }
  }

  async function handleFileSelected(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    try {
      const text = await file.text();
      const result = onImportJson(text);
      setStatusMessage({
        type: "success",
        text: `Imported ${result.importedCount} snapshot${result.importedCount === 1 ? "" : "s"}${
          result.skippedCount > 0 ? ` (${result.skippedCount} duplicate/invalid skipped)` : ""
        }.`,
      });
    } catch (err) {
      setStatusMessage({
        type: "error",
        text: err instanceof Error ? err.message : "Failed to import snapshot backup.",
      });
    }
  }

  function toggleCompareSelection(id: string) {
    setSelectedCompareIds((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length >= 2) return [prev[1], id];
      return [...prev, id];
    });
  }

  const comparePair =
    selectedCompareIds.length === 2
      ? [
          snapshots.find((s) => s.id === selectedCompareIds[0]),
          snapshots.find((s) => s.id === selectedCompareIds[1]),
        ].filter((s): s is DeckSnapshot => Boolean(s))
      : [];

  return (
    <div className="space-y-6">
      {/* Header & Controls */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5 sm:p-6">
        <div className="flex flex-col gap-4 border-b border-slate-800/80 pb-4 lg:flex-row lg:items-start lg:justify-between">
          <div className="flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <History className="h-4.5 w-4.5 text-amber-400" />
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-amber-400">
                Local-First Version History · Zero Accounts
              </p>
              <span className="inline-flex items-center gap-1 rounded border border-emerald-500/35 bg-emerald-500/10 px-2 py-0.5 font-mono text-[10px] text-emerald-300">
                <Lock className="h-3 w-3" />
                Browser-Only Storage
              </span>
            </div>
            <h3 className="mt-1 text-lg font-semibold text-white">
              Saved Deck Snapshots &amp; Version Tracking ({snapshots.length})
            </h3>
            <p className="mt-1 max-w-3xl text-xs leading-relaxed text-slate-400">
              Snapshots stay privately inside your browser&apos;s local storage. Engine version tags
              are preserved on each entry so model/formula changes stay clearly separated from edits
              to your 99.
            </p>

            <div className="mt-3 max-w-md rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2 text-[11px]">
              <div className="flex items-center justify-between gap-2 font-mono">
                <span className="text-slate-400">
                  Local Storage: {storageUsage.kilobytesUsed.toFixed(1)} KB / ~5 MB ·{" "}
                  {snapshots.length}/{storageUsage.maxSnapshots} snapshots
                </span>
                <span
                  className={
                    storageUsage.warningLevel === "high"
                      ? "text-rose-300"
                      : storageUsage.warningLevel === "warn"
                        ? "text-amber-300"
                        : "text-emerald-300"
                  }
                >
                  {storageUsage.percentUsed.toFixed(1)}%
                </span>
              </div>
              <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className={`h-full transition-all ${
                    storageUsage.warningLevel === "high"
                      ? "bg-rose-500"
                      : storageUsage.warningLevel === "warn"
                        ? "bg-amber-400"
                        : "bg-emerald-400"
                  }`}
                  style={{ width: `${Math.min(100, Math.max(storageUsage.bytesUsed > 0 ? 2 : 0, storageUsage.percentUsed))}%` }}
                />
              </div>
              {storageUsage.warningLevel !== "ok" && (
                <p className="mt-1 text-[10px] text-amber-300">
                  Approaching browser storage or 50-snapshot cap — export a JSON backup and prune
                  older snapshots.
                </p>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <input
              ref={fileInputRef}
              type="file"
              accept="application/json,.json"
              onChange={handleFileSelected}
              className="hidden"
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0b1019] px-3 py-2 text-xs font-medium text-slate-200 transition hover:border-sky-400/50 hover:text-sky-200"
            >
              <FileUp className="h-3.5 w-3.5 text-sky-400" />
              Import JSON
            </button>
            <button
              type="button"
              disabled={snapshots.length === 0}
              onClick={handleExportAll}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0b1019] px-3 py-2 text-xs font-medium text-slate-200 transition hover:border-amber-400/50 hover:text-amber-200 disabled:cursor-not-allowed disabled:opacity-45"
            >
              <Download className="h-3.5 w-3.5 text-amber-400" />
              Export All ({snapshots.length})
            </button>

            {snapshots.length > 0 && !confirmClearAll && (
              <button
                type="button"
                onClick={() => setConfirmClearAll(true)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/35 bg-rose-500/10 px-3 py-2 text-xs font-medium text-rose-300 transition hover:bg-rose-500/20"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Clear All
              </button>
            )}
            {confirmClearAll && (
              <div className="flex items-center gap-1.5 rounded-lg border border-rose-500/45 bg-rose-500/15 px-2.5 py-1.5 text-xs">
                <span className="text-rose-200">Delete all {snapshots.length}?</span>
                <button
                  type="button"
                  onClick={() => {
                    onClearAll();
                    setSelectedCompareIds([]);
                    setConfirmClearAll(false);
                    setStatusMessage({
                      type: "success",
                      text: "Cleared all local deck snapshots.",
                    });
                  }}
                  className="rounded bg-rose-500 px-2 py-0.5 font-semibold text-white hover:bg-rose-400"
                >
                  Confirm
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmClearAll(false)}
                  className="rounded bg-slate-800 px-2 py-0.5 text-slate-300 hover:bg-slate-700"
                >
                  Cancel
                </button>
              </div>
            )}
          </div>
        </div>

        {(storageError || statusMessage) && (
          <div
            role="status"
            className={`mt-4 flex items-center justify-between gap-3 rounded-lg border px-3.5 py-2.5 text-xs ${
              storageError || statusMessage?.type === "error"
                ? "border-rose-500/40 bg-rose-500/10 text-rose-200"
                : "border-emerald-500/35 bg-emerald-500/10 text-emerald-200"
            }`}
          >
            <span>{storageError ?? statusMessage?.text}</span>
            <button
              type="button"
              onClick={() => setStatusMessage(null)}
              aria-label="Dismiss notification"
              className="rounded p-0.5 hover:bg-slate-800"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        )}

        <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <label className="relative flex flex-1 items-center">
            <Search className="pointer-events-none absolute left-3 h-3.5 w-3.5 text-slate-500" />
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search snapshots by deck name, commander, version, note, or #hash..."
              className="w-full rounded-lg border border-slate-700/80 bg-[#0b1019] py-2 pl-9 pr-3 text-xs text-slate-100 placeholder:text-slate-500 focus:border-amber-500/60 focus:outline-none"
            />
          </label>

          {onCompareSnapshots && (
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs text-slate-400">
                Select 2 versions to compare ({selectedCompareIds.length}/2)
              </span>
              {comparePair.length === 2 && (
                <button
                  type="button"
                  onClick={() => onCompareSnapshots(comparePair[0], comparePair[1])}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3 py-1.5 text-xs font-semibold text-slate-950 transition hover:bg-sky-400"
                >
                  <GitCompare className="h-3.5 w-3.5" />
                  Compare Selected
                </button>
              )}
            </div>
          )}
        </div>
      </section>

      {/* Multi-Version Progression Summary */}
      {multiVersionLineages.length > 0 && (
        <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
          <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-sky-400">
            Version Progression Tracking
          </p>
          <h3 className="mt-0.5 text-base font-semibold text-white">
            Changes Across Saved Commander Revisions
          </h3>
          <div className="mt-3 space-y-4">
            {multiVersionLineages.map((lineage) => (
              <div
                key={lineage.key}
                className="rounded-lg border border-slate-800 bg-[#0b1019] p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 pb-2.5">
                  <span className="text-sm font-semibold text-white">{lineage.commanderLabel}</span>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[11px] text-slate-400">
                      {lineage.versions.length} versions
                    </span>
                    {onCompareSnapshots && lineage.versions.length >= 2 && (
                      <button
                        type="button"
                        onClick={() =>
                          onCompareSnapshots(
                            lineage.versions[lineage.versions.length - 2],
                            lineage.versions[lineage.versions.length - 1],
                          )
                        }
                        className="inline-flex items-center gap-1 rounded border border-sky-500/35 bg-sky-500/10 px-2 py-0.5 text-[11px] font-medium text-sky-300 hover:border-sky-400"
                      >
                        <GitCompare className="h-3 w-3" />
                        Compare Latest 2
                      </button>
                    )}
                  </div>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full min-w-[540px] border-collapse text-left font-mono text-xs">
                    <thead>
                      <tr className="border-b border-slate-800 text-[10px] uppercase text-slate-500">
                        <th className="py-1.5 pr-3">Version</th>
                        <th className="py-1.5 px-2">Saved</th>
                        <th className="py-1.5 px-2">Power</th>
                        <th className="py-1.5 px-2">Build %</th>
                        <th className="py-1.5 px-2">Brackets</th>
                        <th className="py-1.5 px-2">eCMC</th>
                        <th className="py-1.5 px-2">Cmd Reach</th>
                        <th className="py-1.5 pl-2">Engine</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {lineage.versions.map((ver, idx) => {
                        const prev = idx > 0 ? lineage.versions[idx - 1] : null;
                        const powerDiff = prev
                          ? ver.response.analysis.power_rating - prev.response.analysis.power_rating
                          : null;
                        const verFormula = ver.formulaVersion ?? ver.response.formula_version ?? null;
                        const engineDiffers =
                          Boolean(currentEngineVersion) &&
                          Boolean(ver.engineVersion) &&
                          ver.engineVersion !== currentEngineVersion;
                        const formulaDiffers =
                          Boolean(currentFormulaVersion) &&
                          Boolean(verFormula) &&
                          verFormula !== currentFormulaVersion;

                        return (
                          <tr key={ver.id} className="hover:bg-[#0f1520]">
                            <td className="py-2 pr-3 font-sans font-medium text-slate-200">
                              <button
                                type="button"
                                onClick={() => onLoadSnapshot(ver)}
                                className="hover:text-amber-300 hover:underline"
                              >
                                {ver.versionName}
                              </button>
                            </td>
                            <td className="py-2 px-2 text-[11px] text-slate-400">
                              {formatSavedDate(ver.savedAt)}
                            </td>
                            <td className="py-2 px-2 text-slate-100">
                              {ver.response.analysis.power_rating.toFixed(2)}
                              {powerDiff !== null && Math.abs(powerDiff) >= 0.01 && (
                                <span
                                  className={`ml-1 text-[10px] ${
                                    powerDiff > 0 ? "text-amber-300" : "text-sky-300"
                                  }`}
                                >
                                  ({powerDiff > 0 ? "+" : ""}
                                  {powerDiff.toFixed(2)})
                                </span>
                              )}
                            </td>
                            <td className="py-2 px-2 text-sky-300">
                              {ver.response.analysis.deckbuilding_score.toFixed(1)}%
                            </td>
                            <td className="py-2 px-2 text-slate-300">
                              B{ver.response.analysis.official_bracket.official_bracket} / Eff B
                              {ver.response.analysis.effective_bracket}
                            </td>
                            <td className="py-2 px-2 text-emerald-300">
                              {ver.response.analysis.effective_avg_cmc.toFixed(2)}
                            </td>
                            <td className="py-2 px-2 text-slate-300">
                              {ver.response.simulation?.commander_cast_rate !== null &&
                              ver.response.simulation?.commander_cast_rate !== undefined
                                ? `${(ver.response.simulation.commander_cast_rate * 100).toFixed(1)}%`
                                : "Unknown"}
                            </td>
                            <td className="py-2 pl-2">
                              <span
                                className={`rounded border px-1.5 py-0.5 text-[10px] ${
                                  engineDiffers || formulaDiffers
                                    ? "border-amber-500/40 bg-amber-500/10 text-amber-300"
                                    : "border-slate-700 bg-slate-800/70 text-slate-400"
                                }`}
                              >
                                {ver.engineVersion ? `v${ver.engineVersion}` : "Unknown"}
                                {verFormula ? ` · ${verFormula}` : ""}
                              </span>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Snapshot List */}
      {filteredSnapshots.length === 0 ? (
        <section className="rounded-xl border border-dashed border-slate-800 bg-[#0f1520]/60 p-8 text-center">
          <Archive className="mx-auto h-8 w-8 text-slate-500" />
          <h4 className="mt-3 text-sm font-semibold text-slate-200">
            {snapshots.length === 0
              ? "No saved deck snapshots yet"
              : "No snapshots match your search"}
          </h4>
          <p className="mx-auto mt-1 max-w-md text-xs leading-relaxed text-slate-400">
            {snapshots.length === 0
              ? "Run any deck analysis and click Save Snapshot in the score banner to store versions locally in your browser, or import a previously exported JSON backup."
              : "Try clearing the search query to see all saved snapshots."}
          </p>
        </section>
      ) : (
        <section className="grid gap-3.5 md:grid-cols-2">
          {filteredSnapshots.map((snap) => {
            const { analysis, simulation, commanders } = snap.response;
            const isActive = snap.id === activeSnapshotId;
            const isEditing = editingId === snap.id;
            const isSelectedForCompare = selectedCompareIds.includes(snap.id);
            const snapFormula = snap.formulaVersion ?? snap.response.formula_version ?? null;
            const engineDiffers =
              Boolean(currentEngineVersion) &&
              Boolean(snap.engineVersion) &&
              snap.engineVersion !== currentEngineVersion;
            const formulaDiffers =
              Boolean(currentFormulaVersion) &&
              Boolean(snapFormula) &&
              snapFormula !== currentFormulaVersion;
            const offBracket = getBracketColors(analysis.official_bracket.official_bracket);

            return (
              <article
                key={snap.id}
                className={`flex flex-col justify-between rounded-xl border p-4 transition ${
                  isActive
                    ? "border-amber-500/55 bg-[#131b29]"
                    : "border-slate-800/90 bg-[#0f1520]"
                }`}
              >
                <div>
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded border border-amber-500/35 bg-amber-500/12 px-2 py-0.5 font-mono text-[10px] font-semibold text-amber-300">
                          {snap.versionName}
                        </span>
                        <span
                          className={`rounded border px-1.5 py-0.5 font-mono text-[10px] ${offBracket.badge}`}
                        >
                          B{analysis.official_bracket.official_bracket} Official · Eff B
                          {analysis.effective_bracket}
                        </span>
                        {isActive && (
                          <span className="rounded border border-emerald-500/35 bg-emerald-500/10 px-1.5 py-0.5 font-mono text-[10px] text-emerald-300">
                            Loaded
                          </span>
                        )}
                      </div>

                      {!isEditing ? (
                        <>
                          <h4 className="mt-1.5 truncate text-base font-semibold text-white">
                            {snap.deckName}
                          </h4>
                          <p className="truncate text-xs text-slate-400">
                            {commanders.map((c) => c.name ?? c.input_name).join(" & ") ||
                              "No commander"}
                          </p>
                        </>
                      ) : (
                        <div className="mt-2 space-y-2 rounded-lg border border-slate-700 bg-[#0b1019] p-3">
                          <div className="grid gap-2 sm:grid-cols-2">
                            <input
                              type="text"
                              value={draftDeckName}
                              onChange={(e) => setDraftDeckName(e.target.value)}
                              placeholder="Deck name"
                              className="rounded border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-xs text-slate-100 focus:border-amber-500/60 focus:outline-none"
                            />
                            <input
                              type="text"
                              value={draftVersionName}
                              onChange={(e) => setDraftVersionName(e.target.value)}
                              placeholder="Version label (e.g. v2 - more lands)"
                              className="rounded border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-xs text-slate-100 focus:border-amber-500/60 focus:outline-none"
                            />
                          </div>
                          <textarea
                            rows={2}
                            value={draftNotes}
                            onChange={(e) => setDraftNotes(e.target.value)}
                            placeholder="Optional notes on card changes or goals..."
                            className="w-full rounded border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-xs text-slate-100 focus:border-amber-500/60 focus:outline-none"
                          />
                          <div className="flex items-center justify-end gap-2">
                            <button
                              type="button"
                              onClick={() => setEditingId(null)}
                              className="rounded border border-slate-700 px-2.5 py-1 text-xs text-slate-300 hover:bg-slate-800"
                            >
                              Cancel
                            </button>
                            <button
                              type="button"
                              onClick={() => saveEdit(snap.id)}
                              className="inline-flex items-center gap-1 rounded bg-amber-500 px-2.5 py-1 text-xs font-semibold text-slate-950 hover:bg-amber-400"
                            >
                              <Check className="h-3 w-3" />
                              Save Metadata
                            </button>
                          </div>
                        </div>
                      )}
                    </div>

                    <div className="flex items-center gap-1">
                      {onCompareSnapshots && (
                        <button
                          type="button"
                          onClick={() => toggleCompareSelection(snap.id)}
                          className={`rounded border px-2 py-1 font-mono text-[10px] transition ${
                            isSelectedForCompare
                              ? "border-sky-400 bg-sky-500/20 text-sky-200"
                              : "border-slate-700 bg-[#0b1019] text-slate-400 hover:text-slate-200"
                          }`}
                        >
                          {isSelectedForCompare ? "Selected" : "Select"}
                        </button>
                      )}
                      {!isEditing && (
                        <button
                          type="button"
                          onClick={() => beginEdit(snap)}
                          aria-label={`Edit ${snap.deckName} metadata`}
                          className="rounded border border-slate-800 bg-[#0b1019] p-1.5 text-slate-400 transition hover:border-slate-700 hover:text-white"
                        >
                          <Edit3 className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </div>
                  </div>

                  {snap.notes && !isEditing && (
                    <p className="mt-2 rounded-md border border-slate-800/80 bg-[#0b1019] px-3 py-2 text-xs leading-relaxed text-slate-300">
                      {snap.notes}
                    </p>
                  )}

                  <div className="mt-3 grid grid-cols-4 gap-2 text-xs">
                    <div className="rounded border border-slate-800 bg-[#0b1019] px-2.5 py-2">
                      <span className="text-[10px] text-slate-500">Power</span>
                      <p className="font-mono font-semibold text-white">
                        {analysis.power_rating.toFixed(2)}
                      </p>
                    </div>
                    <div className="rounded border border-slate-800 bg-[#0b1019] px-2.5 py-2">
                      <span className="text-[10px] text-slate-500">Build</span>
                      <p className="font-mono font-semibold text-sky-300">
                        {analysis.deckbuilding_score.toFixed(1)}%
                      </p>
                    </div>
                    <div className="rounded border border-slate-800 bg-[#0b1019] px-2.5 py-2">
                      <span className="text-[10px] text-slate-500">eCMC</span>
                      <p className="font-mono font-semibold text-emerald-300">
                        {analysis.effective_avg_cmc.toFixed(2)}
                      </p>
                    </div>
                    <div className="rounded border border-slate-800 bg-[#0b1019] px-2.5 py-2">
                      <span className="text-[10px] text-slate-500">Combos</span>
                      <p className="font-mono font-semibold text-slate-200">
                        {snap.response.combos.total_exact_combos} exact
                      </p>
                    </div>
                  </div>

                  <div className="mt-2.5 flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-[11px] text-slate-400">
                    <span className="inline-flex items-center gap-1">
                      <Clock className="h-3 w-3 text-slate-500" />
                      {formatSavedDate(snap.savedAt)}
                    </span>
                    <span>#{snap.deckHash.slice(0, 8)}</span>
                    <span
                      className={`inline-flex items-center gap-1 ${
                        engineDiffers || formulaDiffers ? "text-amber-300" : "text-slate-400"
                      }`}
                    >
                      {(engineDiffers || formulaDiffers) && <AlertTriangle className="h-3 w-3" />}
                      Engine {snap.engineVersion ? `v${snap.engineVersion}` : "unknown"}
                      {snapFormula ? ` · Formula ${snapFormula}` : ""}
                      {engineDiffers && currentEngineVersion ? ` (live v${currentEngineVersion})` : ""}
                    </span>
                    <span>{simulation ? `${simulation.iterations} sim runs` : "Static only"}</span>
                  </div>
                </div>

                <div className="mt-3.5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-800/80 pt-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => onLoadSnapshot(snap)}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500/15 px-3 py-1.5 text-xs font-semibold text-amber-300 ring-1 ring-amber-500/35 transition hover:bg-amber-500/25"
                    >
                      <Play className="h-3.5 w-3.5" />
                      Open Analysis
                    </button>
                    <button
                      type="button"
                      onClick={() => onRestoreToEditor(snap)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0b1019] px-2.5 py-1.5 text-xs font-medium text-slate-200 transition hover:border-sky-400/50 hover:text-sky-200"
                    >
                      <RotateCcw className="h-3.5 w-3.5 text-sky-400" />
                      Restore List
                    </button>
                    <button
                      type="button"
                      onClick={() => handleCopyDecklist(snap)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0b1019] px-2.5 py-1.5 text-xs font-medium text-slate-200 transition hover:border-emerald-400/50 hover:text-emerald-200"
                    >
                      {copiedSnapshotId === snap.id ? (
                        <>
                          <Check className="h-3.5 w-3.5 text-emerald-400" />
                          Copied
                        </>
                      ) : (
                        <>
                          <Copy className="h-3.5 w-3.5 text-slate-400" />
                          Copy List
                        </>
                      )}
                    </button>
                    {onCompareVsActive && (
                      <button
                        type="button"
                        onClick={() => onCompareVsActive(snap)}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0b1019] px-2.5 py-1.5 text-xs font-medium text-slate-200 transition hover:border-amber-400/50 hover:text-amber-200"
                      >
                        <GitCompare className="h-3.5 w-3.5 text-amber-400" />
                        vs Active
                      </button>
                    )}
                  </div>

                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => handleExportSingle(snap)}
                      aria-label={`Export ${snap.deckName} snapshot`}
                      title="Export snapshot JSON"
                      className="rounded-lg border border-slate-800 bg-[#0b1019] p-1.5 text-slate-400 transition hover:border-slate-700 hover:text-amber-300"
                    >
                      <Download className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => onDeleteSnapshot(snap.id)}
                      aria-label={`Delete ${snap.deckName} snapshot`}
                      title="Delete snapshot"
                      className="rounded-lg border border-slate-800 bg-[#0b1019] p-1.5 text-slate-400 transition hover:border-rose-500/40 hover:text-rose-300"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              </article>
            );
          })}
        </section>
      )}
    </div>
  );
}
