import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Download,
  Edit3,
  FileSpreadsheet,
  FileUp,
  Lock,
  Plus,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Trash2,
} from "lucide-react";
import { type ChangeEvent, useMemo, useRef, useState } from "react";

import {
  CENSORED_REASONS,
  PROTECTION_OUTCOMES,
  type ProtectionOutcome,
  WIPE_ARCHETYPES,
  WIPE_TYPES,
  type WipeArchetype,
  type WipeLogEntry,
  type WipeSplit,
  type WipeType,
  type CensoredReason,
  createEmptyWipeLogEntry,
  deriveWipeDefaultsFromAnalysis,
  generateSessionId,
  parseWipeLogsCsv,
  serializeWipeLogsCsv,
  suggestNextGameId,
  suggestSessionSplit,
  validateWipeLogCollection,
  validateWipeLogEntry,
} from "../lib/wipeLogger";
import type { DeckAnalyzeResponse } from "../types/api";

interface BoardwipeLoggerViewProps {
  entries: WipeLogEntry[];
  activeDeck: DeckAnalyzeResponse | null;
  onAddOrUpdate: (entry: WipeLogEntry) => void;
  onDelete: (id: string) => void;
  onImportEntries: (imported: WipeLogEntry[]) => void;
  onClearAll: () => void;
  onBackToDeck?: () => void;
}

function downloadCsvFile(filename: string, csvContent: string): void {
  const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

function makeFreshEntryId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `wipe-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

export function BoardwipeLoggerView({
  entries,
  activeDeck,
  onAddOrUpdate,
  onDelete,
  onImportEntries,
  onClearAll,
  onBackToDeck,
}: BoardwipeLoggerViewProps) {
  const [draft, setDraft] = useState<WipeLogEntry>(() =>
    createEmptyWipeLogEntry(entries, activeDeck),
  );
  const [editingId, setEditingId] = useState<string | null>(null);
  const [splitFilter, setSplitFilter] = useState<"all" | WipeSplit>("all");
  const [statusNotice, setStatusNotice] = useState<string | null>(null);
  const [importError, setImportError] = useState<string | null>(null);
  const [confirmClear, setConfirmClear] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const lockedSessionSplit = useMemo(() => {
    const sid = draft.session_id.trim();
    if (!sid) return null;
    const match = entries.find((e) => e.id !== draft.id && e.session_id.trim() === sid);
    return match ? match.split : null;
  }, [draft.id, draft.session_id, entries]);

  const effectiveSplit: WipeSplit = lockedSessionSplit ?? draft.split;
  const effectiveDraft = useMemo(
    () => (effectiveSplit === draft.split ? draft : { ...draft, split: effectiveSplit }),
    [draft, effectiveSplit],
  );

  const draftValidation = useMemo(
    () => validateWipeLogEntry(effectiveDraft, entries, "Form"),
    [effectiveDraft, entries],
  );

  const collectionValidation = useMemo(() => validateWipeLogCollection(entries), [entries]);

  const stats = useMemo(() => {
    const devCount = entries.filter((e) => e.split === "dev").length;
    const holdoutCount = entries.filter((e) => e.split === "holdout").length;
    const estCount = entries.filter((e) => e.pre_wipe_established).length;
    const recCount = entries.filter((e) => e.recovered).length;
    return { total: entries.length, devCount, holdoutCount, estCount, recCount };
  }, [entries]);

  const filteredEntries = useMemo(
    () => (splitFilter === "all" ? entries : entries.filter((e) => e.split === splitFilter)),
    [entries, splitFilter],
  );

  const archetypeMeta = WIPE_ARCHETYPES[draft.archetype];
  const suggestedSplitForSession = suggestSessionSplit(draft.session_id);

  function updateDraft(patch: Partial<WipeLogEntry>) {
    setDraft((prev) => ({ ...prev, ...patch }));
  }

  function handleSessionIdChange(nextSessionId: string) {
    const trimmed = nextSessionId.trim();
    const existing = entries.find(
      (e) => e.id !== draft.id && e.session_id.trim() === trimmed,
    );
    const nextSplit = existing ? existing.split : suggestSessionSplit(trimmed);
    updateDraft({ session_id: nextSessionId, split: nextSplit });
  }

  function handleFillFromActiveDeck() {
    if (!activeDeck) return;
    const defaults = deriveWipeDefaultsFromAnalysis(activeDeck);
    updateDraft({
      deck_id: defaults.deck_id,
      commander_name: defaults.commander_name,
      pod_bracket: defaults.pod_bracket,
      archetype: defaults.archetype,
      recovery_criterion_id: WIPE_ARCHETYPES[defaults.archetype].criterionId,
    });
    setStatusNotice(`Filled deck details from "${defaults.deck_id}" (${defaults.commander_name}).`);
    setImportError(null);
  }

  function handleSave(andCascade = false) {
    if (!draftValidation.valid) return;
    const saved = { ...effectiveDraft };
    onAddOrUpdate(saved);
    setConfirmClear(false);
    setImportError(null);

    if (andCascade) {
      setEditingId(null);
      setDraft({
        ...saved,
        id: makeFreshEntryId(),
        wipe_event_num: saved.wipe_event_num + 1,
        wipe_turn_self: saved.wipe_turn_self + 1,
        protection_outcome: "none",
        recovered: true,
        own_turns_to_recovery: 2,
        censored_reason: "none",
        notes: "",
      });
      setStatusNotice(
        `Saved wipe #${saved.wipe_event_num} (${saved.game_id}); ready for cascade wipe #${
          saved.wipe_event_num + 1
        }.`,
      );
      return;
    }

    const nextEntries = entries.some((e) => e.id === saved.id)
      ? entries.map((e) => (e.id === saved.id ? saved : e))
      : [saved, ...entries];
    setEditingId(null);
    setDraft({
      ...createEmptyWipeLogEntry(nextEntries, activeDeck),
      session_id: saved.session_id,
      split: saved.split,
      deck_id: saved.deck_id,
      deck_version: saved.deck_version,
      commander_name: saved.commander_name,
      archetype: saved.archetype,
      recovery_criterion_id: saved.recovery_criterion_id,
      pod_bracket: saved.pod_bracket,
      seat_order: saved.seat_order,
    });
    setStatusNotice(
      editingId
        ? `Updated ${saved.game_id} (wipe #${saved.wipe_event_num}).`
        : `Saved ${saved.game_id} (wipe #${saved.wipe_event_num}, ${saved.split}).`,
    );
  }

  function handleEdit(entry: WipeLogEntry) {
    setEditingId(entry.id);
    setDraft({ ...entry });
    setStatusNotice(`Editing ${entry.game_id} · wipe #${entry.wipe_event_num}.`);
    setImportError(null);
  }

  function handleCancelEdit() {
    setEditingId(null);
    setDraft(createEmptyWipeLogEntry(entries, activeDeck));
    setStatusNotice(null);
  }

  function handleCsvFileChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const content = typeof reader.result === "string" ? reader.result : "";
      const parsed = parseWipeLogsCsv(content);
      if (parsed.errors.length > 0) {
        setImportError(parsed.errors.slice(0, 3).join(" "));
        setStatusNotice(null);
        return;
      }
      onImportEntries(parsed.entries);
      setImportError(null);
      setStatusNotice(`Imported ${parsed.entries.length} wipe event(s) from CSV.`);
    };
    reader.readAsText(file);
  }

  return (
    <div className="space-y-6">
      {/* Header & Protocol Strip */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <FileSpreadsheet className="h-4 w-4 text-amber-400" />
              <h2 className="text-base font-semibold text-white">
                Boardwipe Real-Game Recovery Logger
              </h2>
              <span
                className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[10px] ${
                  collectionValidation.valid
                    ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                    : "border-rose-500/40 bg-rose-500/10 text-rose-300"
                }`}
              >
                {collectionValidation.valid ? (
                  <>
                    <CheckCircle2 className="h-3 w-3" />
                    Split Hygiene OK
                  </>
                ) : (
                  <>
                    <ShieldAlert className="h-3 w-3" />
                    {collectionValidation.errors.length} Split/Schema Issue(s)
                  </>
                )}
              </span>
            </div>
            <p className="text-xs leading-relaxed text-slate-400">
              Record real Commander boardwipes in the exact 25-column format for{" "}
              <code className="font-mono text-[11px] text-amber-200">boardwipe_eval.py</code>. Keep{" "}
              <code className="font-mono text-[11px] text-sky-200">holdout</code> exports outside
              Git for blind verification.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {activeDeck && (
              <button
                type="button"
                onClick={handleFillFromActiveDeck}
                className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-medium text-amber-200 transition hover:bg-amber-500/20"
              >
                <Sparkles className="h-3.5 w-3.5" />
                Fill from active deck
              </button>
            )}
            {onBackToDeck && (
              <button
                type="button"
                onClick={onBackToDeck}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0b1019] px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-slate-500 hover:text-white"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                {activeDeck ? "Back to Deck" : "Back to Analyzer"}
              </button>
            )}
          </div>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-5">
          <div className="rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2">
            <p className="text-[11px] text-slate-400">Total Wipes</p>
            <p className="font-mono text-base font-semibold text-white">{stats.total}</p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2">
            <p className="text-[11px] text-slate-400">Dev Split</p>
            <p className="font-mono text-base font-semibold text-sky-300">{stats.devCount}</p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2">
            <p className="text-[11px] text-slate-400">Holdout Split</p>
            <p className="font-mono text-base font-semibold text-amber-300">{stats.holdoutCount}</p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2">
            <p className="text-[11px] text-slate-400">Established</p>
            <p className="font-mono text-base font-semibold text-slate-200">{stats.estCount}</p>
          </div>
          <div className="col-span-2 rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2 sm:col-span-1">
            <p className="text-[11px] text-slate-400">Recovered</p>
            <p className="font-mono text-base font-semibold text-emerald-300">{stats.recCount}</p>
          </div>
        </div>
      </section>

      {statusNotice && (
        <div className="rounded-lg border border-emerald-500/35 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-200">
          {statusNotice}
        </div>
      )}

      {importError && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-200">
          CSV import rejected: {importError}
        </div>
      )}

      {/* Structured Log Form */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-white">
            {editingId ? "Edit Logged Wipe Event" : "Log New Wipe Event"}
          </h3>
          {editingId && (
            <button
              type="button"
              onClick={handleCancelEdit}
              className="text-xs text-slate-400 underline hover:text-white"
            >
              Cancel edit
            </button>
          )}
        </div>

        <div className="space-y-6">
          {/* Group 1: Session, Split & Deck */}
          <div className="space-y-3">
            <p className="font-mono text-[11px] uppercase tracking-wider text-amber-400">
              1. Session, Split &amp; Deck
            </p>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <div className="mb-1 flex items-center justify-between">
                  <label htmlFor="wipe-session-id" className="text-xs text-slate-300">
                    Session ID
                  </label>
                  <button
                    type="button"
                    onClick={() => handleSessionIdChange(generateSessionId())}
                    className="inline-flex items-center gap-1 text-[11px] text-amber-300 hover:text-amber-200"
                  >
                    <RefreshCw className="h-2.5 w-2.5" />
                    New Session
                  </button>
                </div>
                <input
                  id="wipe-session-id"
                  type="text"
                  value={draft.session_id}
                  onChange={(e) => handleSessionIdChange(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-3 py-2 font-mono text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                />
                <p className="mt-1 text-[11px] text-slate-500">
                  Suggested by session hash:{" "}
                  <span className="font-mono text-slate-300">{suggestedSplitForSession}</span>
                </p>
              </div>

              <div>
                <div className="mb-1 flex items-center justify-between">
                  <label htmlFor="wipe-game-id" className="text-xs text-slate-300">
                    Game ID
                  </label>
                  <button
                    type="button"
                    onClick={() => updateDraft({ game_id: suggestNextGameId(entries) })}
                    className="text-[11px] text-amber-300 hover:text-amber-200"
                  >
                    Next Game
                  </button>
                </div>
                <input
                  id="wipe-game-id"
                  type="text"
                  value={draft.game_id}
                  onChange={(e) => updateDraft({ game_id: e.target.value })}
                  className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-3 py-2 font-mono text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>

              <div>
                <div className="mb-1 flex items-center justify-between">
                  <span className="text-xs text-slate-300">Split</span>
                  {lockedSessionSplit && (
                    <span className="inline-flex items-center gap-1 text-[10px] text-amber-300">
                      <Lock className="h-2.5 w-2.5" />
                      Locked to session
                    </span>
                  )}
                </div>
                <div className="grid grid-cols-2 gap-1.5 rounded-lg border border-slate-700 bg-[#080c12] p-1">
                  {(["dev", "holdout"] as const).map((splitValue) => {
                    const selected = effectiveSplit === splitValue;
                    return (
                      <button
                        key={splitValue}
                        type="button"
                        disabled={Boolean(lockedSessionSplit)}
                        onClick={() => updateDraft({ split: splitValue })}
                        className={`rounded-md py-1.5 font-mono text-xs font-medium uppercase transition ${
                          selected
                            ? splitValue === "dev"
                              ? "bg-sky-500/20 text-sky-200 ring-1 ring-sky-500/40"
                              : "bg-amber-500/20 text-amber-200 ring-1 ring-amber-500/40"
                            : "text-slate-400 hover:text-slate-200"
                        } disabled:cursor-not-allowed disabled:opacity-75`}
                      >
                        {splitValue}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label htmlFor="wipe-bracket" className="mb-1 block text-xs text-slate-300">
                    Pod Bracket
                  </label>
                  <select
                    id="wipe-bracket"
                    value={draft.pod_bracket}
                    onChange={(e) => updateDraft({ pod_bracket: Number(e.target.value) })}
                    className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-2.5 py-2 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                  >
                    {[1, 2, 3, 4, 5].map((b) => (
                      <option key={b} value={b}>
                        Bracket {b}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="wipe-seat" className="mb-1 block text-xs text-slate-300">
                    Seat
                  </label>
                  <select
                    id="wipe-seat"
                    value={draft.seat_order}
                    onChange={(e) => updateDraft({ seat_order: Number(e.target.value) })}
                    className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-2.5 py-2 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                  >
                    {[1, 2, 3, 4].map((seat) => (
                      <option key={seat} value={seat}>
                        Seat {seat}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label htmlFor="wipe-deck-id" className="mb-1 block text-xs text-slate-300">
                  Deck ID
                </label>
                <input
                  id="wipe-deck-id"
                  type="text"
                  value={draft.deck_id}
                  onChange={(e) => updateDraft({ deck_id: e.target.value })}
                  placeholder="precon_simic_base"
                  className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-3 py-2 font-mono text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="wipe-deck-version" className="mb-1 block text-xs text-slate-300">
                  Deck Version
                </label>
                <input
                  id="wipe-deck-version"
                  type="text"
                  value={draft.deck_version}
                  onChange={(e) => updateDraft({ deck_version: e.target.value })}
                  placeholder="v1.0"
                  className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-3 py-2 font-mono text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="wipe-commander" className="mb-1 block text-xs text-slate-300">
                  Commander Name
                </label>
                <input
                  id="wipe-commander"
                  type="text"
                  value={draft.commander_name}
                  onChange={(e) => updateDraft({ commander_name: e.target.value })}
                  placeholder="Hakbal of the Surging Soul"
                  className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-3 py-2 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="wipe-archetype" className="mb-1 block text-xs text-slate-300">
                  Archetype ({archetypeMeta.criterionId})
                </label>
                <select
                  id="wipe-archetype"
                  value={draft.archetype}
                  onChange={(e) => {
                    const nextArch = e.target.value as WipeArchetype;
                    updateDraft({
                      archetype: nextArch,
                      recovery_criterion_id: WIPE_ARCHETYPES[nextArch].criterionId,
                    });
                  }}
                  className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-2.5 py-2 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                >
                  {(Object.keys(WIPE_ARCHETYPES) as WipeArchetype[]).map((key) => (
                    <option key={key} value={key}>
                      {WIPE_ARCHETYPES[key].label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="rounded-lg border border-sky-500/30 bg-sky-500/10 px-3.5 py-2.5 text-xs text-sky-100">
              <span className="font-mono font-semibold text-sky-300">
                {archetypeMeta.criterionId} Recovery Rule:
              </span>{" "}
              {archetypeMeta.threshold}
            </div>
          </div>

          {/* Group 2: Wipe & Pre-Wipe State */}
          <div className="space-y-3 border-t border-slate-800/80 pt-5">
            <p className="font-mono text-[11px] uppercase tracking-wider text-sky-400">
              2. Wipe &amp; Pre-Wipe Board
            </p>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label htmlFor="wipe-event-num" className="mb-1 block text-xs text-slate-300">
                    Wipe #
                  </label>
                  <input
                    id="wipe-event-num"
                    type="number"
                    min={1}
                    value={draft.wipe_event_num}
                    onChange={(e) =>
                      updateDraft({ wipe_event_num: Math.max(1, Number(e.target.value) || 1) })
                    }
                    className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-3 py-2 font-mono text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="wipe-turn-self" className="mb-1 block text-xs text-slate-300">
                    Your Turn (W)
                  </label>
                  <input
                    id="wipe-turn-self"
                    type="number"
                    min={1}
                    value={draft.wipe_turn_self}
                    onChange={(e) =>
                      updateDraft({ wipe_turn_self: Math.max(1, Number(e.target.value) || 1) })
                    }
                    className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-3 py-2 font-mono text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="wipe-type" className="mb-1 block text-xs text-slate-300">
                  Wipe Type
                </label>
                <select
                  id="wipe-type"
                  value={draft.wipe_type}
                  onChange={(e) => updateDraft({ wipe_type: e.target.value as WipeType })}
                  className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-2.5 py-2 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                >
                  {WIPE_TYPES.map((w) => (
                    <option key={w.value} value={w.value}>
                      {w.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="wipe-protection" className="mb-1 block text-xs text-slate-300">
                  Protection Outcome
                </label>
                <select
                  id="wipe-protection"
                  value={draft.protection_outcome}
                  onChange={(e) =>
                    updateDraft({ protection_outcome: e.target.value as ProtectionOutcome })
                  }
                  className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-2.5 py-2 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                >
                  {PROTECTION_OUTCOMES.map((p) => (
                    <option key={p.value} value={p.value}>
                      {p.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <span className="mb-1 block text-xs text-slate-300">Established before wipe?</span>
                <div className="grid grid-cols-2 gap-1.5 rounded-lg border border-slate-700 bg-[#080c12] p-1">
                  {[true, false].map((val) => (
                    <button
                      key={String(val)}
                      type="button"
                      onClick={() => updateDraft({ pre_wipe_established: val })}
                      className={`rounded-md py-1.5 text-xs font-medium transition ${
                        draft.pre_wipe_established === val
                          ? "bg-emerald-500/20 text-emerald-200 ring-1 ring-emerald-500/40"
                          : "text-slate-400 hover:text-slate-200"
                      }`}
                    >
                      {val ? "Yes (Established)" : "No (Slow start)"}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label htmlFor="wipe-mana-sources" className="mb-1 block text-xs text-slate-300">
                  Pre-Wipe Mana Sources
                </label>
                <input
                  id="wipe-mana-sources"
                  type="number"
                  min={0}
                  value={draft.pre_wipe_mana_sources}
                  onChange={(e) =>
                    updateDraft({
                      pre_wipe_mana_sources: Math.max(0, Number(e.target.value) || 0),
                    })
                  }
                  className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-3 py-2 font-mono text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="wipe-hand-size" className="mb-1 block text-xs text-slate-300">
                  Pre-Wipe Cards in Hand
                </label>
                <input
                  id="wipe-hand-size"
                  type="number"
                  min={0}
                  value={draft.pre_wipe_hand_size}
                  onChange={(e) =>
                    updateDraft({ pre_wipe_hand_size: Math.max(0, Number(e.target.value) || 0) })
                  }
                  className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-3 py-2 font-mono text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="wipe-creatures" className="mb-1 block text-xs text-slate-300">
                  Pre-Wipe Creatures
                </label>
                <input
                  id="wipe-creatures"
                  type="number"
                  min={0}
                  value={draft.pre_wipe_creatures}
                  onChange={(e) =>
                    updateDraft({ pre_wipe_creatures: Math.max(0, Number(e.target.value) || 0) })
                  }
                  className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-3 py-2 font-mono text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="wipe-engines" className="mb-1 block text-xs text-slate-300">
                  Nonland Engines
                </label>
                <input
                  id="wipe-engines"
                  type="number"
                  min={0}
                  value={draft.pre_wipe_nonland_engines}
                  onChange={(e) =>
                    updateDraft({
                      pre_wipe_nonland_engines: Math.max(0, Number(e.target.value) || 0),
                    })
                  }
                  className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-3 py-2 font-mono text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <span className="mb-1 block text-xs text-slate-300">Commander in play?</span>
                <div className="grid grid-cols-2 gap-1.5 rounded-lg border border-slate-700 bg-[#080c12] p-1">
                  {[true, false].map((val) => (
                    <button
                      key={String(val)}
                      type="button"
                      onClick={() => updateDraft({ pre_wipe_commander_in_play: val })}
                      className={`rounded-md py-1.5 text-xs font-medium transition ${
                        draft.pre_wipe_commander_in_play === val
                          ? "bg-amber-500/20 text-amber-200 ring-1 ring-amber-500/40"
                          : "text-slate-400 hover:text-slate-200"
                      }`}
                    >
                      {val ? "Yes (On battlefield)" : "No (Command zone)"}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <span className="mb-1 block text-xs text-slate-300">
                  Commander Tax After Wipe (even number)
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {[0, 2, 4, 6, 8].map((tax) => (
                    <button
                      key={tax}
                      type="button"
                      onClick={() => updateDraft({ commander_tax_after_wipe: tax })}
                      className={`rounded-lg border px-3 py-1.5 font-mono text-xs font-medium transition ${
                        draft.commander_tax_after_wipe === tax
                          ? "border-amber-500/50 bg-amber-500/20 text-amber-200"
                          : "border-slate-700 bg-[#080c12] text-slate-300 hover:border-slate-500"
                      }`}
                    >
                      {tax === 0 ? "0" : `+${tax}`}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Group 3: Recovery Outcome */}
          <div className="space-y-3 border-t border-slate-800/80 pt-5">
            <p className="font-mono text-[11px] uppercase tracking-wider text-emerald-400">
              3. Recovery Outcome
            </p>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <div>
                <span className="mb-1 block text-xs text-slate-300">
                  Did you hit {archetypeMeta.criterionId}?
                </span>
                <div className="grid grid-cols-2 gap-1.5 rounded-lg border border-slate-700 bg-[#080c12] p-1">
                  <button
                    type="button"
                    onClick={() =>
                      updateDraft({
                        recovered: true,
                        own_turns_to_recovery: draft.own_turns_to_recovery ?? 1,
                        censored_reason: "none",
                      })
                    }
                    className={`rounded-md py-1.5 text-xs font-medium transition ${
                      draft.recovered
                        ? "bg-emerald-500/20 text-emerald-200 ring-1 ring-emerald-500/40"
                        : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    Yes (Recovered)
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      updateDraft({
                        recovered: false,
                        own_turns_to_recovery: null,
                        censored_reason:
                          draft.censored_reason === "none"
                            ? "horizon_reached"
                            : draft.censored_reason,
                      })
                    }
                    className={`rounded-md py-1.5 text-xs font-medium transition ${
                      !draft.recovered
                        ? "bg-rose-500/20 text-rose-200 ring-1 ring-rose-500/40"
                        : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    No (Censored)
                  </button>
                </div>
              </div>

              {draft.recovered ? (
                <div>
                  <label htmlFor="wipe-turns-recovery" className="mb-1 block text-xs text-slate-300">
                    Own Turns After Wipe (0 = saved / unaffected)
                  </label>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {[0, 1, 2, 3, 4, 5, 6].map((turnVal) => (
                      <button
                        key={turnVal}
                        type="button"
                        onClick={() => updateDraft({ own_turns_to_recovery: turnVal })}
                        className={`rounded-md border px-2.5 py-1.5 font-mono text-xs transition ${
                          draft.own_turns_to_recovery === turnVal
                            ? "border-emerald-500/50 bg-emerald-500/20 text-emerald-200"
                            : "border-slate-700 bg-[#080c12] text-slate-300 hover:border-slate-500"
                        }`}
                      >
                        {turnVal}
                      </button>
                    ))}
                    <input
                      id="wipe-turns-recovery"
                      type="number"
                      min={0}
                      value={draft.own_turns_to_recovery ?? 0}
                      onChange={(e) =>
                        updateDraft({
                          own_turns_to_recovery: Math.max(0, Number(e.target.value) || 0),
                        })
                      }
                      className="w-16 rounded-lg border border-slate-700 bg-[#080c12] px-2.5 py-1.5 font-mono text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                    />
                  </div>
                </div>
              ) : (
                <div>
                  <label htmlFor="wipe-censored-reason" className="mb-1 block text-xs text-slate-300">
                    Why Not Recovered (Censored Reason)
                  </label>
                  <select
                    id="wipe-censored-reason"
                    value={draft.censored_reason}
                    onChange={(e) =>
                      updateDraft({ censored_reason: e.target.value as CensoredReason })
                    }
                    className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-2.5 py-2 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                  >
                    {CENSORED_REASONS.filter((c) => c.value !== "none").map((reason) => (
                      <option key={reason.value} value={reason.value}>
                        {reason.label}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div>
                <div className="mb-1 flex items-center justify-between">
                  <label htmlFor="wipe-notes" className="text-xs text-slate-300">
                    Notes (optional)
                  </label>
                  <span className="font-mono text-[10px] text-slate-500">
                    {draft.notes.length}/120
                  </span>
                </div>
                <input
                  id="wipe-notes"
                  type="text"
                  maxLength={120}
                  value={draft.notes}
                  onChange={(e) => updateDraft({ notes: e.target.value })}
                  placeholder="e.g. Farewell exiled graveyard + rocks"
                  className="w-full rounded-lg border border-slate-700 bg-[#080c12] px-3 py-2 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>
            </div>
          </div>

          {/* Live Validation Banners */}
          {draftValidation.errors.length > 0 && (
            <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
              <p className="font-semibold">Fix before saving:</p>
              <ul className="mt-1 list-disc space-y-0.5 pl-4">
                {draftValidation.errors.map((err) => (
                  <li key={err}>{err}</li>
                ))}
              </ul>
            </div>
          )}

          {draftValidation.warnings.length > 0 && (
            <div className="flex items-start gap-2 rounded-lg border border-amber-500/35 bg-amber-500/10 p-3 text-xs text-amber-200">
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-300" />
              <div className="space-y-0.5">
                {draftValidation.warnings.map((warn) => (
                  <p key={warn}>{warn}</p>
                ))}
              </div>
            </div>
          )}

          {/* Submit Buttons */}
          <div className="flex flex-wrap items-center gap-2.5 pt-1">
            <button
              type="button"
              disabled={!draftValidation.valid}
              onClick={() => handleSave(false)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 px-4 py-2 text-xs font-semibold text-slate-950 transition hover:bg-amber-400 disabled:cursor-not-allowed disabled:opacity-45"
            >
              <Plus className="h-3.5 w-3.5" />
              {editingId ? "Update Wipe Event" : "Save Wipe Event"}
            </button>
            {!editingId && (
              <button
                type="button"
                disabled={!draftValidation.valid}
                onClick={() => handleSave(true)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-sky-500/40 bg-sky-500/15 px-3.5 py-2 text-xs font-medium text-sky-200 transition hover:bg-sky-500/25 disabled:cursor-not-allowed disabled:opacity-45"
              >
                Save + Log Cascade Wipe (#{draft.wipe_event_num + 1})
              </button>
            )}
          </div>
        </div>
      </section>

      {/* Logged Events Toolbar & List */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="inline-flex flex-wrap gap-1 rounded-lg border border-slate-800 bg-[#080c12] p-1">
            {(
              [
                ["all", `All (${stats.total})`],
                ["dev", `Dev (${stats.devCount})`],
                ["holdout", `Holdout (${stats.holdoutCount})`],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setSplitFilter(key)}
                className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
                  splitFilter === key
                    ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,text/csv"
              className="hidden"
              onChange={handleCsvFileChange}
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#080c12] px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-slate-500 hover:text-white"
            >
              <FileUp className="h-3.5 w-3.5 text-sky-400" />
              Import CSV
            </button>
            <button
              type="button"
              disabled={stats.devCount === 0}
              onClick={() =>
                downloadCsvFile("boardwipe_logs_dev.csv", serializeWipeLogsCsv(entries, "dev"))
              }
              className="inline-flex items-center gap-1.5 rounded-lg border border-sky-500/40 bg-sky-500/10 px-3 py-1.5 text-xs font-medium text-sky-200 transition hover:bg-sky-500/20 disabled:cursor-not-allowed disabled:opacity-45"
            >
              <Download className="h-3.5 w-3.5" />
              Export Dev CSV
            </button>
            <button
              type="button"
              disabled={stats.holdoutCount === 0}
              onClick={() =>
                downloadCsvFile(
                  "boardwipe_logs_holdout.csv",
                  serializeWipeLogsCsv(entries, "holdout"),
                )
              }
              title="Keep holdout exports outside Git for blind scoring"
              className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-medium text-amber-200 transition hover:bg-amber-500/20 disabled:cursor-not-allowed disabled:opacity-45"
            >
              <Download className="h-3.5 w-3.5" />
              Export Holdout (Keep outside Git)
            </button>
            <button
              type="button"
              disabled={stats.total === 0}
              onClick={() =>
                downloadCsvFile("boardwipe_logs_all.csv", serializeWipeLogsCsv(entries, "all"))
              }
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#080c12] px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-slate-500 disabled:cursor-not-allowed disabled:opacity-45"
            >
              <Download className="h-3.5 w-3.5" />
              Export All CSV
            </button>
            {stats.total > 0 &&
              (confirmClear ? (
                <button
                  type="button"
                  onClick={() => {
                    onClearAll();
                    setConfirmClear(false);
                    setEditingId(null);
                    setStatusNotice("Cleared all stored boardwipe logs.");
                  }}
                  className="rounded-lg border border-rose-500/50 bg-rose-500/20 px-3 py-1.5 text-xs font-semibold text-rose-200 hover:bg-rose-500/30"
                >
                  Confirm Clear?
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => setConfirmClear(true)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-[#080c12] px-3 py-1.5 text-xs text-slate-400 hover:border-rose-500/40 hover:text-rose-300"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Clear All
                </button>
              ))}
          </div>
        </div>

        {filteredEntries.length === 0 ? (
          <div className="mt-4 rounded-lg border border-dashed border-slate-800 bg-[#0b1019] p-6 text-center text-xs text-slate-400">
            No boardwipe events logged in this filter yet. Fill in the form above after a game
            and export clean CSVs ready for{" "}
            <code className="font-mono text-amber-200">boardwipe_eval.py</code>.
          </div>
        ) : (
          <div className="mt-4 space-y-2.5">
            {filteredEntries.map((entry) => (
              <div
                key={entry.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-800 bg-[#0b1019] px-3.5 py-3"
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-white">
                      {entry.game_id} · #{entry.wipe_event_num}
                    </span>
                    <span
                      className={`rounded px-1.5 py-0.5 font-mono text-[10px] uppercase ${
                        entry.split === "dev"
                          ? "bg-sky-500/15 text-sky-300"
                          : "bg-amber-500/15 text-amber-300"
                      }`}
                    >
                      {entry.split}
                    </span>
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                      {entry.recovery_criterion_id}
                    </span>
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-medium ${
                        entry.pre_wipe_established
                          ? "bg-emerald-500/15 text-emerald-300"
                          : "bg-slate-800 text-slate-400"
                      }`}
                    >
                      {entry.pre_wipe_established ? "Established" : "Unestablished"}
                    </span>
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                        entry.recovered
                          ? "bg-emerald-500/20 text-emerald-200"
                          : "bg-rose-500/20 text-rose-200"
                      }`}
                    >
                      {entry.recovered
                        ? `Recovered (+${entry.own_turns_to_recovery}t)`
                        : `Censored (${entry.censored_reason})`}
                    </span>
                  </div>
                  <p className="truncate text-xs text-slate-300">
                    <span className="font-medium text-white">{entry.commander_name}</span> ·{" "}
                    <code className="font-mono text-[11px] text-slate-400">{entry.deck_id}</code>{" "}
                    ({entry.deck_version}) · T{entry.wipe_turn_self} {entry.wipe_type} · Bracket{" "}
                    {entry.pod_bracket} · Seat {entry.seat_order}
                    {entry.notes ? ` — "${entry.notes}"` : ""}
                  </p>
                </div>

                <div className="flex shrink-0 items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => handleEdit(entry)}
                    className="inline-flex items-center gap-1 rounded border border-slate-700 bg-[#0f1520] px-2.5 py-1 text-xs text-slate-300 hover:border-amber-400/50 hover:text-amber-200"
                  >
                    <Edit3 className="h-3 w-3" />
                    Edit
                  </button>
                  <button
                    type="button"
                    aria-label={`Delete ${entry.game_id} wipe ${entry.wipe_event_num}`}
                    onClick={() => onDelete(entry.id)}
                    className="inline-flex items-center rounded border border-slate-700 bg-[#0f1520] px-2 py-1 text-xs text-slate-400 hover:border-rose-500/50 hover:text-rose-300"
                  >
                    <Trash2 className="h-3 w-3" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
