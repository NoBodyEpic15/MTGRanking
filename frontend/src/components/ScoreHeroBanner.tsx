import {
  AlertCircle,
  AlertTriangle,
  BookmarkPlus,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Copy,
  Download,
  Info,
  Printer,
  ShieldAlert,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { MANA_COLOR_META, getBracketColors, getCardImageUrl } from "../lib/cards";
import {
  buildSafeReportFilename,
  formatDeckAnalysisMarkdown,
} from "../lib/reportExport";
import type { DeckAnalyzeResponse, PillarKey } from "../types/api";
import { METRIC_EXPLANATIONS, MetricExplainer } from "./MetricExplainer";

interface ScoreHeroBannerProps {
  data: DeckAnalyzeResponse;
  engineVersion?: string | null;
  onInspectPillar: (key?: PillarKey) => void;
  onInspectCard?: (cardName: string) => void;
  onJumpToGameChangers?: () => void;
  onSaveSnapshot?: (params: { versionName: string; notes: string }) => boolean;
  suggestedVersionName?: string;
  snapshotNotice?: string | null;
}

export function ScoreHeroBanner({
  data,
  engineVersion,
  onInspectPillar,
  onInspectCard,
  onJumpToGameChangers,
  onSaveSnapshot,
  suggestedVersionName = "v1",
  snapshotNotice,
}: ScoreHeroBannerProps) {
  const [warningsExpanded, setWarningsExpanded] = useState(false);
  const [saveOpen, setSaveOpen] = useState(false);
  const [exportMenuOpen, setExportMenuOpen] = useState(false);
  const [showAllGameChangers, setShowAllGameChangers] = useState(false);
  const [versionInput, setVersionInput] = useState(suggestedVersionName);
  const [notesInput, setNotesInput] = useState("");
  const [copiedReport, setCopiedReport] = useState(false);
  const exportMenuRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setShowAllGameChangers(false);
    setExportMenuOpen(false);
  }, [data.deck_hash]);

  useEffect(() => {
    if (!exportMenuOpen) return;

    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setExportMenuOpen(false);
      }
    }

    function handlePointerDown(e: MouseEvent) {
      if (exportMenuRef.current && !exportMenuRef.current.contains(e.target as Node)) {
        setExportMenuOpen(false);
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    window.addEventListener("mousedown", handlePointerDown);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
      window.removeEventListener("mousedown", handlePointerDown);
    };
  }, [exportMenuOpen]);

  async function handleCopyMarkdown() {
    try {
      const md = formatDeckAnalysisMarkdown(data, {
        engineVersion: data.engine_version ?? engineVersion ?? null,
      });
      await navigator.clipboard.writeText(md);
      setCopiedReport(true);
      window.setTimeout(() => setCopiedReport(false), 2000);
    } catch {
      // Fallback: download file if clipboard permission is unavailable.
      handleDownloadMarkdown();
    }
  }

  function handleDownloadMarkdown() {
    const md = formatDeckAnalysisMarkdown(data, {
      engineVersion: data.engine_version ?? engineVersion ?? null,
    });
    const label =
      data.deck_name ||
      data.commanders.map((c) => c.name ?? c.input_name).join(" ") ||
      "commander-deck";
    const filename = buildSafeReportFilename("mtgranking-report", label);
    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  }

  const {
    analysis,
    legality,
    commanders,
    deck_name,
    combo_warning,
    simulation,
    simulation_warning,
  } = data;
  const offStyle = getBracketColors(analysis.official_bracket.official_bracket);
  const effStyle = getBracketColors(analysis.effective_bracket);
  const { mismatch_alert } = analysis;

  const gameChangers = analysis.official_bracket.game_changers;
  const visibleGameChangers = showAllGameChangers ? gameChangers : gameChangers.slice(0, 8);
  const hiddenGameChangerCount = Math.max(0, gameChangers.length - visibleGameChangers.length);

  const issueCount =
    legality.errors.length +
    legality.warnings.length +
    (combo_warning ? 1 : 0) +
    (simulation_warning ? 1 : 0);

  const mismatchClasses =
    mismatch_alert.direction === "aligned"
      ? "border-emerald-500/30 bg-emerald-500/8 text-emerald-200"
      : mismatch_alert.direction === "under_bracketed"
        ? "border-amber-500/40 bg-amber-500/10 text-amber-200"
        : "border-rose-500/40 bg-rose-500/10 text-rose-200";

  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5 sm:p-6">
      <div className="flex flex-col gap-4 border-b border-slate-800/80 pb-5 md:flex-row md:items-center md:justify-between">
        <div className="flex items-center gap-4">
          <div className="flex -space-x-3">
            {commanders.length > 0 ? (
              commanders.map((cmd, idx) => {
                const cmdName = cmd.name ?? cmd.input_name;
                const img = getCardImageUrl(cmd, 0, "art_crop");
                return (
                  <button
                    key={`${cmd.input_name}-${idx}`}
                    type="button"
                    onClick={() => onInspectCard?.(cmdName)}
                    title={`Inspect ${cmdName}`}
                    className="rounded-lg transition hover:scale-105 focus:outline-none focus:ring-2 focus:ring-amber-400/60"
                  >
                    {img ? (
                      <img
                        src={img}
                        alt={cmdName}
                        className="h-14 w-20 rounded-lg border border-slate-700 object-cover shadow"
                      />
                    ) : (
                      <div className="flex h-14 w-16 items-center justify-center rounded-lg border border-slate-700 bg-slate-800 font-mono text-xs text-slate-400">
                        CMD
                      </div>
                    )}
                  </button>
                );
              })
            ) : (
              <div className="flex h-14 w-16 items-center justify-center rounded-lg border border-slate-700 bg-slate-800 font-mono text-xs text-slate-400">
                DECK
              </div>
            )}
          </div>

          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="truncate text-lg font-semibold tracking-tight text-white sm:text-xl">
                {deck_name ||
                  commanders.map((c) => c.name ?? c.input_name).join(" & ") ||
                  "Untitled Commander Deck"}
              </h2>
              <span className="rounded border border-slate-700 bg-slate-800/80 px-2 py-0.5 font-mono text-[10px] uppercase text-slate-300">
                {data.source_type}
              </span>
              <span
                className={`rounded border px-2 py-0.5 font-mono text-[10px] font-medium ${
                  legality.is_legal
                    ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                    : "border-rose-500/35 bg-rose-500/10 text-rose-300"
                }`}
              >
                {legality.total_cards} Cards · {legality.is_legal ? "Legal" : "Draft / Warnings"}
              </span>
              <span
                className={`rounded border px-2 py-0.5 font-mono text-[10px] font-medium ${
                  simulation
                    ? "border-sky-500/35 bg-sky-500/10 text-sky-300"
                    : "border-amber-500/40 bg-amber-500/12 text-amber-300"
                }`}
              >
                {simulation
                  ? `Goldfish Sim: ${simulation.iterations.toLocaleString()} hands`
                  : "Static Analysis Only"}
              </span>
            </div>
            <div className="mt-1.5 flex flex-wrap items-center gap-2 text-xs text-slate-400">
              <span>
                {commanders.length > 0 ? (
                  <span className="inline-flex flex-wrap items-center gap-1">
                    {commanders.map((c, idx) => {
                      const cmdName = c.name ?? c.input_name;
                      return (
                        <span key={`${cmdName}-${idx}`} className="inline-flex items-center gap-1">
                          {idx > 0 && <span className="text-slate-600">//</span>}
                          <button
                            type="button"
                            onClick={() => onInspectCard?.(cmdName)}
                            className="font-medium text-slate-200 underline-offset-2 hover:text-amber-300 hover:underline"
                          >
                            {cmdName}
                          </button>
                        </span>
                      );
                    })}
                  </span>
                ) : (
                  "No commander specified"
                )}
              </span>
              <span className="text-slate-700">|</span>
              <div className="flex items-center gap-1">
                {(legality.color_identity.length > 0 ? legality.color_identity : ["C"]).map(
                  (pip) => (
                    <span
                      key={pip}
                      className={`inline-flex h-4 w-4 items-center justify-center rounded-full border font-mono text-[9px] font-bold ${
                        MANA_COLOR_META[pip]?.badgeClass ?? MANA_COLOR_META.C.badgeClass
                      }`}
                    >
                      {pip}
                    </span>
                  ),
                )}
              </div>
              <span className="text-slate-700">|</span>
              <span>{analysis.total_lands} Lands</span>
              <span className="font-mono text-slate-500">#{data.deck_hash.slice(0, 8)}</span>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 self-start md:self-center print:hidden">
          {onSaveSnapshot && (
            <button
              type="button"
              onClick={() => {
                setVersionInput(suggestedVersionName);
                setSaveOpen((v) => !v);
              }}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs font-medium text-amber-200 transition hover:bg-amber-500/20"
            >
              <BookmarkPlus className="h-3.5 w-3.5 text-amber-400" />
              Save Version
            </button>
          )}

          <div ref={exportMenuRef} className="relative">
            <button
              type="button"
              onClick={() => setExportMenuOpen((v) => !v)}
              aria-expanded={exportMenuOpen}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-700 bg-[#151d2b] px-3 py-2 text-xs font-medium text-slate-200 transition hover:border-sky-400/50 hover:text-sky-200"
            >
              <Download className="h-3.5 w-3.5 text-sky-400" />
              {copiedReport ? "Copied .md" : "Export"}
              <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
            </button>

            {exportMenuOpen && (
              <div
                role="menu"
                aria-label="Export deck report"
                className="absolute right-0 top-full z-40 mt-1.5 w-44 max-w-[calc(100vw-2rem)] overflow-hidden rounded-lg border border-slate-700 bg-[#0b1019] p-1 text-xs shadow-2xl"
              >
                <button
                  type="button"
                  role="menuitem"
                  onClick={() => {
                    void handleCopyMarkdown();
                    setExportMenuOpen(false);
                  }}
                  className="flex w-full items-center gap-2 rounded-md px-2.5 py-2 text-left text-slate-200 transition hover:bg-slate-800"
                >
                  {copiedReport ? (
                    <Check className="h-3.5 w-3.5 text-emerald-400" />
                  ) : (
                    <Copy className="h-3.5 w-3.5 text-sky-400" />
                  )}
                  <span>{copiedReport ? "Copied Markdown" : "Copy Markdown"}</span>
                </button>
                <button
                  type="button"
                  role="menuitem"
                  onClick={() => {
                    handleDownloadMarkdown();
                    setExportMenuOpen(false);
                  }}
                  className="flex w-full items-center gap-2 rounded-md px-2.5 py-2 text-left text-slate-200 transition hover:bg-slate-800"
                >
                  <Download className="h-3.5 w-3.5 text-emerald-400" />
                  <span>Download .md</span>
                </button>
                <button
                  type="button"
                  role="menuitem"
                  onClick={() => {
                    setExportMenuOpen(false);
                    window.print();
                  }}
                  className="flex w-full items-center gap-2 rounded-md px-2.5 py-2 text-left text-slate-200 transition hover:bg-slate-800"
                >
                  <Printer className="h-3.5 w-3.5 text-slate-300" />
                  <span>Print / PDF</span>
                </button>
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={() => onInspectPillar()}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-700 bg-[#151d2b] px-3 py-2 text-xs font-medium text-slate-200 transition hover:border-amber-500/45 hover:text-amber-200"
          >
            <Info className="h-3.5 w-3.5 text-amber-400" />
            How It&apos;s Scored
          </button>
        </div>
      </div>

      {onSaveSnapshot && saveOpen && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const saved = onSaveSnapshot({
              versionName: versionInput,
              notes: notesInput,
            });
            if (saved) {
              setSaveOpen(false);
              setNotesInput("");
            }
          }}
          className="mt-4 flex flex-col gap-2.5 rounded-lg border border-amber-500/35 bg-[#0b1019] p-3.5 sm:flex-row sm:items-center"
        >
          <input
            type="text"
            value={versionInput}
            onChange={(e) => setVersionInput(e.target.value)}
            placeholder="Version tag (e.g. v2 - added interaction)"
            className="rounded border border-slate-700 bg-[#0f1520] px-3 py-1.5 text-xs text-slate-100 placeholder:text-slate-500 focus:border-amber-500/60 focus:outline-none sm:w-52"
          />
          <input
            type="text"
            value={notesInput}
            onChange={(e) => setNotesInput(e.target.value)}
            placeholder="Optional version notes (cuts, swaps, goals)..."
            className="flex-1 rounded border border-slate-700 bg-[#0f1520] px-3 py-1.5 text-xs text-slate-100 placeholder:text-slate-500 focus:border-amber-500/60 focus:outline-none"
          />
          <div className="flex items-center gap-2">
            <button
              type="submit"
              className="inline-flex items-center gap-1 rounded bg-amber-500 px-3 py-1.5 text-xs font-semibold text-slate-950 transition hover:bg-amber-400"
            >
              <Check className="h-3.5 w-3.5" />
              Save Locally
            </button>
            <button
              type="button"
              onClick={() => setSaveOpen(false)}
              className="rounded border border-slate-700 px-2.5 py-1.5 text-xs text-slate-300 hover:bg-slate-800"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      {snapshotNotice && (
        <div className="mt-3 flex items-center gap-2 rounded-lg border border-emerald-500/35 bg-emerald-500/10 px-3.5 py-2 text-xs text-emerald-200">
          <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-400" />
          <span>{snapshotNotice}</span>
        </div>
      )}

      <div className="mt-5 grid gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
        <div
          role="button"
          tabIndex={0}
          onClick={() => onInspectPillar("effective_speed")}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              onInspectPillar("effective_speed");
            }
          }}
          className="cursor-pointer rounded-lg border border-slate-800 bg-[#0b1019] p-4 text-left transition hover:border-slate-700"
        >
          <div className="flex items-center justify-between gap-2">
            <p className="font-mono text-[11px] uppercase tracking-wider text-slate-400">
              Power Rating
            </p>
            <div className="flex items-center gap-1.5">
              <span className="font-mono text-[10px] text-slate-500">Static score</span>
              <MetricExplainer explanation={METRIC_EXPLANATIONS.power_rating} align="left" />
            </div>
          </div>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="font-mono text-3xl font-bold text-white">
              {analysis.power_rating.toFixed(2)}
            </span>
            <span className="font-mono text-xs text-slate-500">/ 10.0</span>
          </div>
          <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
            <div
              className="h-full rounded-full bg-amber-400 transition-all"
              style={{ width: `${Math.min(100, Math.max(4, analysis.power_rating * 10))}%` }}
            />
          </div>
        </div>

        <div
          role="button"
          tabIndex={0}
          onClick={() => onInspectPillar("synergy")}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              onInspectPillar("synergy");
            }
          }}
          className="cursor-pointer rounded-lg border border-slate-800 bg-[#0b1019] p-4 text-left transition hover:border-slate-700"
        >
          <div className="flex items-center justify-between gap-2">
            <p className="font-mono text-[11px] uppercase tracking-wider text-slate-400">
              Deckbuilding Score
            </p>
            <MetricExplainer
              explanation={METRIC_EXPLANATIONS.deckbuilding_score}
              evidenceItems={analysis.active_lenses.map((l) => l.display_name)}
            />
          </div>
          <div className="mt-2 flex items-baseline gap-1">
            <span className="font-mono text-3xl font-bold text-sky-300">
              {analysis.deckbuilding_score.toFixed(1)}%
            </span>
          </div>
          <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
            <div
              className="h-full rounded-full bg-sky-400 transition-all"
              style={{ width: `${Math.min(100, Math.max(4, analysis.deckbuilding_score))}%` }}
            />
          </div>
        </div>

        <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-4">
          <div className="flex items-center justify-between gap-2">
            <p className="font-mono text-[11px] uppercase tracking-wider text-slate-400">
              Official Bracket
            </p>
            <div className="flex items-center gap-1.5">
              <span className="font-mono text-[10px] text-slate-500">Dec 2026</span>
              <MetricExplainer
                explanation={METRIC_EXPLANATIONS.official_bracket}
                evidenceItems={analysis.official_bracket.game_changers.map((gc) => gc.name)}
              />
            </div>
          </div>
          <div className="mt-2 flex items-center gap-2">
            <span
              className={`rounded-md border px-2.5 py-1 font-mono text-lg font-bold ${offStyle.badge}`}
            >
              Bracket {analysis.official_bracket.official_bracket}
            </span>
            <span className="text-sm font-medium text-slate-200">
              {analysis.official_bracket.bracket_name}
            </span>
          </div>
          <p className="mt-2.5 truncate font-mono text-[11px] text-slate-400">
            {analysis.official_bracket.game_changer_count} Game Changers (
            {analysis.official_bracket.permanent_fast_mana_count} Fast Mana)
          </p>
        </div>

        <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-4">
          <div className="flex items-center justify-between gap-2">
            <p className="font-mono text-[11px] uppercase tracking-wider text-slate-400">
              Play Power Bracket
            </p>
            <MetricExplainer explanation={METRIC_EXPLANATIONS.effective_bracket} />
          </div>
          <div className="mt-2 flex items-center gap-2">
            <span
              className={`rounded-md border px-2.5 py-1 font-mono text-lg font-bold ${effStyle.badge}`}
            >
              Bracket {analysis.effective_bracket}
            </span>
            <span className="text-sm font-medium text-slate-200">
              {analysis.effective_bracket_name}
            </span>
          </div>
          <p className="mt-2.5 font-mono text-[11px] text-slate-400">
            Avg CMC {analysis.raw_avg_cmc.toFixed(2)} -&gt; Effective eCMC{" "}
            <span className="text-emerald-300">{analysis.effective_avg_cmc.toFixed(2)}</span>
          </p>
        </div>
      </div>

      {analysis.official_bracket.reasons.length > 0 && (
        <div className="mt-3.5 rounded-lg border border-slate-800/80 bg-[#0b1019] px-4 py-3">
          <p className="font-mono text-[11px] uppercase tracking-wider text-slate-400">
            What Sets Your Bracket
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            {analysis.official_bracket.reasons.map((trigger, idx) => (
              <div
                key={`${trigger.rule}-${idx}`}
                className="rounded-md border border-slate-700/80 bg-[#151d2b] px-2.5 py-1.5 text-xs text-slate-200"
              >
                <span className="font-mono font-semibold text-amber-300">
                  B{trigger.minimum_bracket}+
                </span>{" "}
                <span>{trigger.message}</span>
              </div>
            ))}
          </div>
          {gameChangers.length > 0 && (
            <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
              <span className="text-[11px] text-slate-400">
                Game Changers ({gameChangers.length}):
              </span>
              {visibleGameChangers.map((gc) => (
                <button
                  key={gc.name}
                  type="button"
                  onClick={() => onInspectCard?.(gc.name)}
                  className={`rounded border px-2 py-0.5 text-[11px] transition hover:border-amber-400 ${
                    gc.is_permanent_fast_mana
                      ? "border-rose-500/40 bg-rose-500/10 text-rose-300"
                      : "border-slate-700 bg-slate-800/80 text-slate-200"
                  }`}
                >
                  {gc.name}
                </button>
              ))}
              {gameChangers.length > 8 && (
                <button
                  type="button"
                  onClick={() => setShowAllGameChangers((v) => !v)}
                  className="rounded border border-slate-700 bg-[#151d2b] px-2 py-0.5 font-mono text-[11px] text-slate-300 transition hover:border-slate-500 hover:text-white"
                >
                  {showAllGameChangers ? "Show fewer" : `+${hiddenGameChangerCount} more`}
                </button>
              )}
              {onJumpToGameChangers && gameChangers.length > 8 && (
                <button
                  type="button"
                  onClick={onJumpToGameChangers}
                  className="rounded border border-amber-500/35 bg-amber-500/10 px-2 py-0.5 text-[11px] font-medium text-amber-200 transition hover:bg-amber-500/20"
                >
                  Filter in Decklist
                </button>
              )}
            </div>
          )}
        </div>
      )}

      <div className={`mt-3.5 flex items-start gap-3 rounded-lg border px-4 py-3 ${mismatchClasses}`}>
        {mismatch_alert.direction === "aligned" ? (
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
        ) : (
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
        )}
        <div>
          <p className="text-sm font-semibold">{mismatch_alert.headline}</p>
          <p className="mt-0.5 text-xs leading-relaxed opacity-90">{mismatch_alert.explanation}</p>
        </div>
      </div>

      {!simulation && (
        <div className="mt-3 flex items-start gap-2.5 rounded-lg border border-amber-500/35 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-200">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
          <div>
            <span className="font-semibold">Static Analysis Only: </span>
            <span>
              {simulation_warning ??
                "Goldfish simulation did not run for this deck; simulation metrics are Unknown and scores reflect static analysis only."}
            </span>
          </div>
        </div>
      )}

      {issueCount > 0 && (
        <div className="mt-3 rounded-lg border border-slate-800 bg-[#0b1019]">
          <button
            type="button"
            onClick={() => setWarningsExpanded((v) => !v)}
            className="flex w-full items-center justify-between px-4 py-2.5 text-left text-xs font-medium text-slate-300 hover:text-white"
          >
            <span className="flex items-center gap-2">
              <AlertTriangle className="h-3.5 w-3.5 text-amber-400" />
              {issueCount} Deck Notice{issueCount === 1 ? "" : "s"}
              {!legality.is_legal && (
                <span className="rounded bg-rose-500/15 px-1.5 py-0.5 font-mono text-[10px] text-rose-300">
                  Draft / Legality Warnings
                </span>
              )}
            </span>
            {warningsExpanded ? (
              <ChevronUp className="h-4 w-4 text-slate-400" />
            ) : (
              <ChevronDown className="h-4 w-4 text-slate-400" />
            )}
          </button>

          {warningsExpanded && (
            <div className="space-y-1.5 border-t border-slate-800 px-4 py-3 text-xs">
              {simulation_warning && (
                <div className="flex items-start gap-2 text-amber-300">
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  <span>{simulation_warning}</span>
                </div>
              )}
              {combo_warning && (
                <div className="flex items-start gap-2 text-amber-300">
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  <span>{combo_warning}</span>
                </div>
              )}
              {legality.errors.map((err, i) => (
                <div key={`err-${i}`} className="flex items-start gap-2 text-rose-300">
                  <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  <span>
                    <strong className="font-mono">[{err.code}]</strong> {err.message}
                  </span>
                </div>
              ))}
              {legality.warnings.map((warn, i) => (
                <div key={`warn-${i}`} className="flex items-start gap-2 text-amber-200/90">
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  <span>
                    <strong className="font-mono">[{warn.code}]</strong> {warn.message}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
