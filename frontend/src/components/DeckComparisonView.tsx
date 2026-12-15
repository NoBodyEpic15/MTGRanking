import {
  AlertTriangle,
  ArrowLeftRight,
  Check,
  CheckCircle2,
  Copy,
  Download,
  GitCompare,
  Layers,
  Loader2,
  MinusCircle,
  PlusCircle,
  Printer,
  Scale,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { ApiRequestError, analyzeDeckCached } from "../lib/api";
import { getBracketColors } from "../lib/cards";
import {
  type ComparisonSideInput,
  type SimulationMetricRow,
  compareDeckAnalyses,
} from "../lib/deckCompare";
import { type DeckSnapshot, deriveDefaultDeckName } from "../lib/historyStorage";
import { formatArchetypeLabel } from "../lib/intelligence";
import {
  buildSafeReportFilename,
  formatDeckComparisonMarkdown,
} from "../lib/reportExport";
import { formatEventCheckpointRange, formatSimRate } from "../lib/simulation";
import type { DeckAnalyzeResponse, PillarKey, SampleDeckSummary } from "../types/api";

interface DeckComparisonViewProps {
  activeDeck: DeckAnalyzeResponse | null;
  activeDeckLabel: string | null;
  currentEngineVersion: string | null;
  snapshots: DeckSnapshot[];
  samples: SampleDeckSummary[];
  initialSideA?: ComparisonSideInput | null;
  initialSideB?: ComparisonSideInput | null;
  onInspectCardFromDeck: (cardName: string, data: DeckAnalyzeResponse) => void;
}

const SHORT_PILLAR_LABEL: Record<PillarKey, string> = {
  card_quality: "Quality",
  synergy: "Synergy",
  wincons_combos: "Wincons",
  effective_speed: "Speed",
  interaction_resilience: "Interaction",
  mana_base_consistency: "Mana Base",
};

function formatSigned(val: number, decimals = 2): string {
  const prefix = val > 0 ? "+" : "";
  return `${prefix}${val.toFixed(decimals)}`;
}

function formatSimCell(
  row: SimulationMetricRow,
  side: "A" | "B",
): string {
  const value = side === "A" ? row.valueA : row.valueB;
  const note = side === "A" ? row.noteA : row.noteB;
  if (note) return note;
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "Unknown";
  }
  if (row.format === "count") return `${value.toLocaleString()} runs`;
  if (row.format === "rate") {
    return value === 0 ? "0.0% (0 hits)" : `${(value * 100).toFixed(1)}%`;
  }
  if (row.format === "turn") return `T${value.toFixed(2)}`;
  return value.toFixed(2);
}

function formatSimDelta(row: SimulationMetricRow): string {
  if (row.delta === null || Number.isNaN(row.delta)) return "—";
  if (row.format === "count") {
    return `${row.delta > 0 ? "+" : ""}${row.delta.toLocaleString()}`;
  }
  if (row.format === "rate") {
    const pct = row.delta * 100;
    return `${pct > 0 ? "+" : ""}${pct.toFixed(1)} pp`;
  }
  if (row.format === "turn") {
    return `${row.delta > 0 ? "+" : ""}${row.delta.toFixed(2)}T`;
  }
  return formatSigned(row.delta, 2);
}

interface SlotLoaderProps {
  slotTitle: string;
  accent: "amber" | "sky";
  side: ComparisonSideInput | null;
  activeDeck: DeckAnalyzeResponse | null;
  activeDeckLabel: string | null;
  currentEngineVersion: string | null;
  snapshots: DeckSnapshot[];
  samples: SampleDeckSummary[];
  onSelectSide: (next: ComparisonSideInput) => void;
}

function ComparisonSlotPicker({
  slotTitle,
  accent,
  side,
  activeDeck,
  activeDeckLabel,
  currentEngineVersion,
  snapshots,
  samples,
  onSelectSide,
}: SlotLoaderProps) {
  const [pasteOpen, setPasteOpen] = useState(false);
  const [rawInput, setRawInput] = useState("");
  const [customLabel, setCustomLabel] = useState("");
  const [loading, setLoading] = useState(false);
  const [slotError, setSlotError] = useState<string | null>(null);

  async function loadSample(sampleId: string) {
    if (!sampleId) return;
    setLoading(true);
    setSlotError(null);
    try {
      const sampleMeta = samples.find((s) => s.id === sampleId);
      const { data } = await analyzeDeckCached({ sample_deck_id: sampleId });
      onSelectSide({
        label: sampleMeta?.title ?? deriveDefaultDeckName(data),
        engineVersion: data.engine_version ?? currentEngineVersion,
        formulaVersion: data.formula_version ?? null,
        data,
      });
    } catch (err) {
      setSlotError(err instanceof Error ? err.message : "Failed to load sample.");
    } finally {
      setLoading(false);
    }
  }

  async function handleAnalyzeCustom(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = rawInput.trim();
    if (!trimmed) return;
    setLoading(true);
    setSlotError(null);
    try {
      const isSingleUrl =
        (trimmed.toLowerCase().startsWith("http://") ||
          trimmed.toLowerCase().startsWith("https://")) &&
        !trimmed.includes("\n");
      const { data } = await analyzeDeckCached(
        isSingleUrl
          ? { url: trimmed, deck_name: customLabel.trim() || undefined }
          : { decklist_text: trimmed, deck_name: customLabel.trim() || undefined },
      );
      onSelectSide({
        label: customLabel.trim() || deriveDefaultDeckName(data),
        engineVersion: data.engine_version ?? currentEngineVersion,
        formulaVersion: data.formula_version ?? null,
        data,
      });
      setPasteOpen(false);
    } catch (err) {
      if (err instanceof ApiRequestError) {
        setSlotError(err.detail?.message ?? err.message);
      } else {
        setSlotError(err instanceof Error ? err.message : "Failed to analyze decklist.");
      }
    } finally {
      setLoading(false);
    }
  }

  const borderClass =
    accent === "amber" ? "border-amber-500/35" : "border-sky-500/35";
  const badgeClass =
    accent === "amber"
      ? "bg-amber-500/15 text-amber-300 border-amber-500/35"
      : "bg-sky-500/15 text-sky-300 border-sky-500/35";

  return (
    <div className={`min-w-0 overflow-hidden rounded-xl border ${borderClass} bg-[#0b1019] p-4`}>
      <div className="flex min-w-0 flex-wrap items-center justify-between gap-2">
        <div className="min-w-0 flex-1">
          <span className={`inline-block rounded border px-2 py-0.5 font-mono text-[10px] font-semibold uppercase ${badgeClass}`}>
            {slotTitle}
          </span>
          <h4 className="mt-1.5 truncate text-sm font-semibold text-white">
            {side ? side.label : "Select a deck to compare"}
          </h4>
          {side && (
            <p className="truncate font-mono text-[11px] text-slate-400">
              {side.data.commanders.map((c) => c.name ?? c.input_name).join(" & ") ||
                "No commander"}{" "}
              · #{side.data.deck_hash.slice(0, 8)} ·{" "}
              {side.engineVersion ? `Engine v${side.engineVersion}` : "Engine unknown"}
              {side.formulaVersion ? ` · Formula ${side.formulaVersion}` : ""}
            </p>
          )}
        </div>

        {loading && <Loader2 className="h-4 w-4 shrink-0 animate-spin text-amber-400" />}
      </div>

      <div className="mt-3 flex min-w-0 flex-wrap gap-2 print:hidden">
        {activeDeck && (
          <button
            type="button"
            disabled={loading}
            onClick={() =>
              onSelectSide({
                label: activeDeckLabel || deriveDefaultDeckName(activeDeck),
                engineVersion: activeDeck.engine_version ?? currentEngineVersion,
                formulaVersion: activeDeck.formula_version ?? null,
                data: activeDeck,
              })
            }
            className="rounded-lg border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-[11px] font-medium text-slate-200 transition hover:border-amber-400/50 disabled:opacity-50"
          >
            Use Active Deck
          </button>
        )}

        {snapshots.length > 0 && (
          <select
            aria-label={`Load saved snapshot into ${slotTitle}`}
            disabled={loading}
            defaultValue=""
            onChange={(e) => {
              const snap = snapshots.find((s) => s.id === e.target.value);
              e.target.value = "";
              if (!snap) return;
              onSelectSide({
                label: `${snap.deckName} (${snap.versionName})`,
                engineVersion: snap.engineVersion ?? snap.response.engine_version ?? null,
                formulaVersion: snap.formulaVersion ?? snap.response.formula_version ?? null,
                data: snap.response,
              });
            }}
            className="w-full min-w-0 max-w-full rounded-lg border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-[11px] text-slate-200 focus:border-amber-500/60 focus:outline-none sm:w-auto"
          >
            <option value="">Load Saved Snapshot...</option>
            {snapshots.map((snap) => (
              <option key={snap.id} value={snap.id}>
                {snap.deckName} · {snap.versionName}
              </option>
            ))}
          </select>
        )}

        {samples.length > 0 && (
          <select
            aria-label={`Load sample deck into ${slotTitle}`}
            disabled={loading}
            defaultValue=""
            onChange={(e) => {
              const val = e.target.value;
              e.target.value = "";
              loadSample(val);
            }}
            className="w-full min-w-0 max-w-full rounded-lg border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-[11px] text-slate-200 focus:border-amber-500/60 focus:outline-none sm:w-auto"
          >
            <option value="">Load Calibrated Sample...</option>
            {samples.map((sample) => (
              <option key={sample.id} value={sample.id}>
                {sample.title} (B{sample.target_bracket})
              </option>
            ))}
          </select>
        )}

        <button
          type="button"
          onClick={() => setPasteOpen((v) => !v)}
          className="rounded-lg border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-[11px] font-medium text-slate-300 transition hover:border-sky-400/50 hover:text-sky-200"
        >
          {pasteOpen ? "Close Paste / URL" : "Paste List / URL"}
        </button>
      </div>

      {slotError && (
        <p className="mt-2 rounded border border-rose-500/35 bg-rose-500/10 px-2.5 py-1.5 text-xs text-rose-200">
          {slotError}
        </p>
      )}

      {pasteOpen && (
        <form onSubmit={handleAnalyzeCustom} className="mt-3 space-y-2 border-t border-slate-800 pt-3">
          <input
            type="text"
            value={customLabel}
            onChange={(e) => setCustomLabel(e.target.value)}
            placeholder="Optional version label (e.g. Revised Mana Base)"
            className="w-full rounded border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-xs text-slate-100 placeholder:text-slate-500 focus:border-amber-500/60 focus:outline-none"
          />
          <textarea
            rows={4}
            value={rawInput}
            onChange={(e) => setRawInput(e.target.value)}
            placeholder="Paste an Archidekt/Moxfield URL or plain-text Commander decklist..."
            className="w-full rounded border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 font-mono text-[11px] text-slate-100 placeholder:text-slate-600 focus:border-amber-500/60 focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading || !rawInput.trim()}
            className="rounded bg-amber-500 px-3 py-1.5 text-xs font-semibold text-slate-950 transition hover:bg-amber-400 disabled:opacity-50"
          >
            {loading ? "Analyzing..." : `Analyze for ${slotTitle}`}
          </button>
        </form>
      )}
    </div>
  );
}

export function DeckComparisonView({
  activeDeck,
  activeDeckLabel,
  currentEngineVersion,
  snapshots,
  samples,
  initialSideA,
  initialSideB,
  onInspectCardFromDeck,
}: DeckComparisonViewProps) {
  const [sideA, setSideA] = useState<ComparisonSideInput | null>(() => {
    if (initialSideA) return initialSideA;
    if (activeDeck) {
      return {
        label: activeDeckLabel || deriveDefaultDeckName(activeDeck),
        engineVersion: activeDeck.engine_version ?? currentEngineVersion,
        formulaVersion: activeDeck.formula_version ?? null,
        data: activeDeck,
      };
    }
    if (snapshots.length >= 2) {
      return {
        label: `${snapshots[1].deckName} (${snapshots[1].versionName})`,
        engineVersion: snapshots[1].engineVersion ?? snapshots[1].response.engine_version ?? null,
        formulaVersion:
          snapshots[1].formulaVersion ?? snapshots[1].response.formula_version ?? null,
        data: snapshots[1].response,
      };
    }
    return null;
  });

  const [sideB, setSideB] = useState<ComparisonSideInput | null>(() => {
    if (initialSideB) return initialSideB;
    if (snapshots.length >= 2 && !activeDeck) {
      return {
        label: `${snapshots[0].deckName} (${snapshots[0].versionName})`,
        engineVersion: snapshots[0].engineVersion ?? snapshots[0].response.engine_version ?? null,
        formulaVersion:
          snapshots[0].formulaVersion ?? snapshots[0].response.formula_version ?? null,
        data: snapshots[0].response,
      };
    }
    return null;
  });

  const [curveMetricMode, setCurveMetricMode] = useState<"effective" | "raw">("effective");
  const [copiedComparison, setCopiedComparison] = useState(false);

  useEffect(() => {
    if (initialSideA) setSideA(initialSideA);
    if (initialSideB) setSideB(initialSideB);
  }, [initialSideA, initialSideB]);

  const report = useMemo(
    () => (sideA && sideB ? compareDeckAnalyses(sideA, sideB) : null),
    [sideA, sideB],
  );

  function handleSwapSides() {
    setSideA(sideB);
    setSideB(sideA);
  }

  async function handleCopyComparisonMarkdown() {
    if (!report) return;
    try {
      const md = formatDeckComparisonMarkdown(report);
      await navigator.clipboard.writeText(md);
      setCopiedComparison(true);
      window.setTimeout(() => setCopiedComparison(false), 2000);
    } catch {
      handleDownloadComparisonMarkdown();
    }
  }

  function handleDownloadComparisonMarkdown() {
    if (!report) return;
    const md = formatDeckComparisonMarkdown(report);
    const filename = buildSafeReportFilename(
      "mtgranking-compare",
      `${report.sideA.label}-vs-${report.sideB.label}`,
    );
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

  return (
    <div className="space-y-6">
      {/* Header & Dual Slot Loader */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5 sm:p-6">
        <div className="flex flex-col gap-3 border-b border-slate-800/80 pb-4 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <GitCompare className="h-4.5 w-4.5 text-sky-400" />
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-sky-400">
                Side-by-Side Architecture &amp; Version Diff
              </p>
            </div>
            <h3 className="mt-1 text-lg font-semibold text-white">
              Advanced Deck &amp; Revision Comparison
            </h3>
            <p className="mt-1 max-w-3xl text-xs leading-relaxed text-slate-400">
              Compare two decks or two revisions of the same deck across card diffs, mana curve,
              analytical pillars, detected strategies, combos, and Goldfish telemetry.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 self-start print:hidden">
            {report && (
              <>
                <button
                  type="button"
                  onClick={handleCopyComparisonMarkdown}
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0b1019] px-2.5 py-2 text-xs font-medium text-slate-200 transition hover:border-sky-400/50 hover:text-sky-200"
                >
                  {copiedComparison ? (
                    <>
                      <Check className="h-3.5 w-3.5 text-emerald-400" />
                      Copied .md
                    </>
                  ) : (
                    <>
                      <Copy className="h-3.5 w-3.5 text-sky-400" />
                      Copy .md
                    </>
                  )}
                </button>
                <button
                  type="button"
                  onClick={handleDownloadComparisonMarkdown}
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0b1019] px-2.5 py-2 text-xs font-medium text-slate-200 transition hover:border-emerald-400/50 hover:text-emerald-200"
                >
                  <Download className="h-3.5 w-3.5 text-emerald-400" />
                  Download .md
                </button>
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0b1019] px-2.5 py-2 text-xs font-medium text-slate-200 transition hover:border-slate-500 hover:text-white"
                >
                  <Printer className="h-3.5 w-3.5 text-slate-300" />
                  Print / PDF
                </button>
              </>
            )}
            <button
              type="button"
              disabled={!sideA && !sideB}
              onClick={handleSwapSides}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0b1019] px-3 py-2 text-xs font-medium text-slate-200 transition hover:border-amber-400/50 disabled:opacity-45"
            >
              <ArrowLeftRight className="h-3.5 w-3.5 text-amber-400" />
              Swap A &lt;-&gt; B
            </button>
          </div>
        </div>

        <div className="mt-4 grid min-w-0 gap-4 lg:grid-cols-2">
          <ComparisonSlotPicker
            slotTitle="Deck A (Baseline)"
            accent="amber"
            side={sideA}
            activeDeck={activeDeck}
            activeDeckLabel={activeDeckLabel}
            currentEngineVersion={currentEngineVersion}
            snapshots={snapshots}
            samples={samples}
            onSelectSide={setSideA}
          />
          <ComparisonSlotPicker
            slotTitle="Deck B (Comparison)"
            accent="sky"
            side={sideB}
            activeDeck={activeDeck}
            activeDeckLabel={activeDeckLabel}
            currentEngineVersion={currentEngineVersion}
            snapshots={snapshots}
            samples={samples}
            onSelectSide={setSideB}
          />
        </div>

        {/* Neutral Guardrail Notice */}
        <div className="mt-4 flex items-start gap-2.5 rounded-lg border border-slate-700/80 bg-[#0b1019] px-4 py-3 text-xs text-slate-300">
          <Scale className="mt-0.5 h-4 w-4 shrink-0 text-sky-400" />
          <p className="leading-relaxed">
            <strong className="text-white">Trade-off evaluation only:</strong> MTGRanking does not
            declare an automatic &ldquo;winner&rdquo; based solely on Power Rating. Higher speed or
            lower eCMC often trades away bracket eligibility, interaction coverage, or consistency.
          </p>
        </div>
      </section>

      {!report && (
        <section className="rounded-xl border border-dashed border-slate-800 bg-[#0f1520]/60 p-8 text-center">
          <GitCompare className="mx-auto h-8 w-8 text-slate-500" />
          <h4 className="mt-3 text-sm font-semibold text-slate-200">
            Select two decks to generate a full trade-off comparison
          </h4>
          <p className="mx-auto mt-1 max-w-lg text-xs leading-relaxed text-slate-400">
            Pick your active deck, a saved history snapshot, a calibrated sample build, or paste a
            list/URL in both Deck A and Deck B above.
          </p>
        </section>
      )}

      {report && (
        <>
          {/* Context Warnings: Engine/Formula Version, Simulation Uncertainty, Combo Lookup */}
          {(report.engineVersionMismatch ||
            report.formulaVersionMismatch ||
            (report.simulation.hasA && report.simulation.hasB) ||
            report.combos.unavailableA ||
            report.combos.unavailableB) && (
            <section className="space-y-2.5">
              {(report.engineVersionMismatch || report.formulaVersionMismatch) && (
                <div className="flex items-start gap-2.5 rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                  <div className="space-y-1">
                    {report.engineVersionMismatch && (
                      <p>
                        <span className="font-semibold">Engine Version Mismatch: </span>
                        Deck A used Engine v{report.sideA.engineVersion ?? "unknown"} while Deck B
                        used Engine v{report.sideB.engineVersion ?? "unknown"}. Pillar and score
                        changes may reflect model calibration differences in addition to card changes.
                      </p>
                    )}
                    {report.formulaVersionMismatch && (
                      <p>
                        <span className="font-semibold">Formula Version Mismatch: </span>
                        Deck A used Formula {report.sideA.formulaVersion ?? "unknown"} while Deck B
                        used Formula {report.sideB.formulaVersion ?? "unknown"}. Re-run older
                        snapshots on the live engine before comparing raw point weights.
                      </p>
                    )}
                  </div>
                </div>
              )}

              {report.simulation.hasA && report.simulation.hasB && (
                <div className="flex items-start gap-2.5 rounded-xl border border-sky-500/35 bg-sky-500/10 px-4 py-3 text-xs text-sky-100">
                  <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-sky-300" />
                  <div>
                    {report.simulation.hasConfidenceIntervals ? (
                      <>
                        <span className="font-semibold">
                          Statistical Sampling Comparison (95% Wilson CIs Active):{" "}
                        </span>
                        Overlapping 95% Wilson intervals in the EventCurve table below indicate
                        differences that may reflect Monte Carlo sampling variance rather than true
                        timing separation. Intervals measure sampling error only.
                      </>
                    ) : (
                      <>
                        <span className="font-semibold">Monte Carlo Uncertainty Notice: </span>
                        Confidence intervals are not yet exported on the live{" "}
                        <span className="font-mono">/analyze</span> endpoint.{" "}
                        {report.simulation.smallDifferenceNoiseRisk
                          ? "Several observed simulation deltas (<3 percentage points or <0.15 turns at 1,000 trials) fall inside typical Monte Carlo sampling noise and should not be over-interpreted."
                          : "Treat small simulation shifts cautiously until 95% Wilson confidence intervals are exposed."}
                      </>
                    )}
                  </div>
                </div>
              )}

              {(report.combos.unavailableA || report.combos.unavailableB) && (
                <div className="flex items-start gap-2.5 rounded-xl border border-amber-500/35 bg-[#0f1520] px-4 py-3 text-xs text-amber-200">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                  <div>
                    <span className="font-semibold">Incomplete Combo Lookup Notice: </span>
                    {report.combos.unavailableA
                      ? `Deck A: ${report.combos.warningA ?? "Spellbook combo lookup unavailable (do not treat 0 as verified zero combos)"}. `
                      : ""}
                    {report.combos.unavailableB
                      ? `Deck B: ${report.combos.warningB ?? "Spellbook combo lookup unavailable (do not treat 0 as verified zero combos)"}.`
                      : ""}
                  </div>
                </div>
              )}
            </section>
          )}

          {/* Key Trade-Off Highlights + Bracket / Summary Matrix */}
          <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
            <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-amber-400">
              Structural Trade-Offs &amp; Bracket Summary
            </p>
            <h3 className="mt-0.5 text-base font-semibold text-white">
              What Changed Between {report.sideA.label} and {report.sideB.label}
            </h3>

            <div className="mt-3 grid gap-3 md:grid-cols-2">
              {report.tradeOffs.map((item) => {
                const style =
                  item.tone === "gain"
                    ? "border-emerald-500/35 bg-emerald-500/8 text-emerald-100"
                    : item.tone === "caution"
                      ? "border-amber-500/40 bg-amber-500/10 text-amber-100"
                      : "border-sky-500/35 bg-[#0b1019] text-slate-100";
                return (
                  <div key={item.id} className={`rounded-lg border p-3.5 text-xs ${style}`}>
                    <div className="flex items-start gap-2">
                      {item.tone === "gain" ? (
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                      ) : item.tone === "caution" ? (
                        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                      ) : (
                        <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-sky-400" />
                      )}
                      <div>
                        <p className="font-semibold">{item.headline}</p>
                        <p className="mt-1 text-[11px] leading-relaxed text-slate-300">
                          {item.detail}
                        </p>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3 text-xs">
                <span className="text-slate-400">Power Rating (Ref Score)</span>
                <div className="mt-1 flex items-baseline justify-between font-mono">
                  <span className="text-amber-300">{report.powerA.toFixed(2)}</span>
                  <span className="text-slate-500">-&gt;</span>
                  <span className="text-sky-300">{report.powerB.toFixed(2)}</span>
                  <span className="font-semibold text-white">
                    ({formatSigned(report.powerDelta)})
                  </span>
                </div>
              </div>

              <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3 text-xs">
                <span className="text-slate-400">Deckbuilding Score</span>
                <div className="mt-1 flex items-baseline justify-between font-mono">
                  <span className="text-amber-300">{report.deckbuildingA.toFixed(1)}%</span>
                  <span className="text-slate-500">-&gt;</span>
                  <span className="text-sky-300">{report.deckbuildingB.toFixed(1)}%</span>
                  <span className="font-semibold text-white">
                    ({formatSigned(report.deckbuildingDelta, 1)}%)
                  </span>
                </div>
              </div>

              <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3 text-xs">
                <span className="text-slate-400">Official / Effective Bracket</span>
                <div className="mt-1 flex flex-wrap items-center gap-1.5 font-mono">
                  <span
                    className={`rounded border px-1.5 py-0.5 text-[10px] ${
                      getBracketColors(report.officialBracketA).badge
                    }`}
                  >
                    B{report.officialBracketA} (Eff B{report.effectiveBracketA})
                  </span>
                  <span className="text-slate-500">-&gt;</span>
                  <span
                    className={`rounded border px-1.5 py-0.5 text-[10px] ${
                      getBracketColors(report.officialBracketB).badge
                    }`}
                  >
                    B{report.officialBracketB} (Eff B{report.effectiveBracketB})
                  </span>
                </div>
              </div>

              <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3 text-xs">
                <span className="text-slate-400">Mana Curve &amp; Lands</span>
                <div className="mt-1 font-mono text-[11px] text-slate-200">
                  eCMC {report.effectiveAvgCmcA.toFixed(2)} -&gt;{" "}
                  <span className="text-emerald-300">{report.effectiveAvgCmcB.toFixed(2)}</span> ·{" "}
                  {report.totalLandsA} -&gt; {report.totalLandsB} lands
                </div>
              </div>
            </div>

            {(report.gameChangersAdded.length > 0 ||
              report.gameChangersRemoved.length > 0 ||
              report.fastManaDelta !== 0) && (
              <div className="mt-3 flex flex-wrap items-center gap-2 rounded-lg border border-slate-800 bg-[#0b1019] px-3.5 py-2.5 text-xs">
                <span className="font-mono text-[11px] uppercase text-slate-400">
                  Game Changer Shifts:
                </span>
                {report.gameChangersAdded.map((name) => (
                  <button
                    key={`gc-add-${name}`}
                    type="button"
                    onClick={() => onInspectCardFromDeck(name, report.sideB.data)}
                    className="rounded border border-emerald-500/35 bg-emerald-500/10 px-2 py-0.5 text-[11px] text-emerald-200 hover:border-amber-400"
                  >
                    + {name}
                  </button>
                ))}
                {report.gameChangersRemoved.map((name) => (
                  <button
                    key={`gc-rem-${name}`}
                    type="button"
                    onClick={() => onInspectCardFromDeck(name, report.sideA.data)}
                    className="rounded border border-rose-500/35 bg-rose-500/10 px-2 py-0.5 text-[11px] text-rose-200 hover:border-amber-400"
                  >
                    - {name}
                  </button>
                ))}
                {report.fastManaDelta !== 0 && (
                  <span className="font-mono text-[11px] text-amber-300">
                    ({report.fastManaDelta > 0 ? "+" : ""}
                    {report.fastManaDelta} Perm Fast Mana)
                  </span>
                )}
              </div>
            )}
          </section>

          {/* Visual Pillar Comparison & Mana Curve Overlay */}
          <section className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-amber-400">
                Analytical Pillars Side-by-Side
              </p>
              <h3 className="mt-0.5 text-base font-semibold text-white">
                Six-Pillar Trade-Off Profile (0–10)
              </h3>

              <div className="mt-3 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={report.pillars.map((p) => ({
                      name: SHORT_PILLAR_LABEL[p.key] ?? p.label,
                      DeckA: Number(p.scoreA.toFixed(2)),
                      DeckB: Number(p.scoreB.toFixed(2)),
                    }))}
                    margin={{ top: 10, right: 10, left: -16, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                    <XAxis dataKey="name" stroke="#94a3b8" tick={{ fill: "#cbd5e1", fontSize: 11 }} />
                    <YAxis domain={[0, 10]} stroke="#94a3b8" tick={{ fill: "#64748b", fontSize: 11 }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0b1019",
                        borderColor: "#334155",
                        borderRadius: "8px",
                        color: "#f8fafc",
                        fontSize: "12px",
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: "11px" }} />
                    <Bar dataKey="DeckA" name={`A: ${report.sideA.label}`} fill="#f59e0b" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="DeckB" name={`B: ${report.sideB.label}`} fill="#38bdf8" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="mt-3 grid grid-cols-2 gap-2 text-xs sm:grid-cols-3">
                {report.pillars.map((p) => (
                  <div
                    key={p.key}
                    className="rounded border border-slate-800 bg-[#0b1019] px-2.5 py-2"
                  >
                    <span className="block truncate text-[11px] text-slate-400">
                      {SHORT_PILLAR_LABEL[p.key] ?? p.label}
                    </span>
                    <div className="mt-0.5 flex items-baseline justify-between font-mono text-[11px]">
                      <span className="text-slate-200">
                        {p.scoreA.toFixed(1)} -&gt; {p.scoreB.toFixed(1)}
                      </span>
                      <span
                        className={
                          p.delta > 0.05
                            ? "text-emerald-300"
                            : p.delta < -0.05
                              ? "text-rose-300"
                              : "text-slate-500"
                        }
                      >
                        {formatSigned(p.delta, 2)}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-sky-400">
                    Mana Curve Overlay
                  </p>
                  <h3 className="mt-0.5 text-base font-semibold text-white">
                    {curveMetricMode === "effective"
                      ? "Effective eCMC Distribution (A vs B)"
                      : "Raw Printed CMC Distribution (A vs B)"}
                  </h3>
                </div>
                <div className="inline-flex rounded-lg border border-slate-800 bg-[#080c12] p-0.5 text-[11px]">
                  <button
                    type="button"
                    onClick={() => setCurveMetricMode("effective")}
                    className={`rounded px-2.5 py-1 font-medium transition ${
                      curveMetricMode === "effective"
                        ? "bg-emerald-500/20 text-emerald-300"
                        : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    Effective eCMC
                  </button>
                  <button
                    type="button"
                    onClick={() => setCurveMetricMode("raw")}
                    className={`rounded px-2.5 py-1 font-medium transition ${
                      curveMetricMode === "raw"
                        ? "bg-sky-500/20 text-sky-300"
                        : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    Raw CMC
                  </button>
                </div>
              </div>

              <div className="mt-3 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={report.manaCurveOverlay.map((b) => ({
                      cmc_label: b.cmc_label,
                      DeckA: curveMetricMode === "effective" ? b.effA : b.rawA,
                      DeckB: curveMetricMode === "effective" ? b.effB : b.rawB,
                    }))}
                    margin={{ top: 10, right: 10, left: -16, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                    <XAxis dataKey="cmc_label" stroke="#94a3b8" tick={{ fill: "#cbd5e1", fontSize: 11 }} />
                    <YAxis allowDecimals={false} stroke="#94a3b8" tick={{ fill: "#64748b", fontSize: 11 }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0b1019",
                        borderColor: "#334155",
                        borderRadius: "8px",
                        color: "#f8fafc",
                        fontSize: "12px",
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: "11px" }} />
                    <Bar dataKey="DeckA" name={`A: ${report.sideA.label}`} fill="#f59e0b" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="DeckB" name={`B: ${report.sideB.label}`} fill="#10b981" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="mt-3 grid grid-cols-3 gap-2 font-mono text-[11px] text-slate-300">
                <div className="rounded border border-slate-800 bg-[#0b1019] px-2.5 py-2">
                  <span className="block text-[10px] text-slate-500">Raw Avg CMC</span>
                  {report.rawAvgCmcA.toFixed(2)} -&gt; {report.rawAvgCmcB.toFixed(2)}
                </div>
                <div className="rounded border border-slate-800 bg-[#0b1019] px-2.5 py-2">
                  <span className="block text-[10px] text-slate-500">Effective eCMC</span>
                  {report.effectiveAvgCmcA.toFixed(2)} -&gt; {report.effectiveAvgCmcB.toFixed(2)}
                </div>
                <div className="rounded border border-slate-800 bg-[#0b1019] px-2.5 py-2">
                  <span className="block text-[10px] text-slate-500">Untapped Lands</span>
                  {(report.untappedRatioA * 100).toFixed(0)}% -&gt;{" "}
                  {(report.untappedRatioB * 100).toFixed(0)}%
                </div>
              </div>
            </div>
          </section>

          {/* Card Additions & Removals */}
          <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3.5">
              <div>
                <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-amber-400">
                  Decklist Diff (Click any card to inspect)
                </p>
                <h3 className="mt-0.5 text-base font-semibold text-white">
                  Added, Removed &amp; Commander Changes
                </h3>
              </div>
              <span className="font-mono text-xs text-slate-400">
                {report.unchangedMainboardCopies} unchanged mainboard copies ·{" "}
                {report.cardsRemoved.reduce((a, c) => a + c.deltaQuantity, 0)} removed ·{" "}
                {report.cardsAdded.reduce((a, c) => a + c.deltaQuantity, 0)} added
              </span>
            </div>

            {report.commandersChanged && (
              <div className="mt-3 rounded-lg border border-amber-500/35 bg-amber-500/10 p-3 text-xs">
                <p className="font-semibold text-amber-200">Command Zone Changed</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {report.commandersRemoved.map((c) => (
                    <button
                      key={`cmd-rem-${c.name}`}
                      type="button"
                      onClick={() => onInspectCardFromDeck(c.name, report.sideA.data)}
                      className="rounded border border-rose-500/40 bg-rose-500/15 px-2.5 py-1 text-rose-200 hover:border-amber-400"
                    >
                      - Commander: {c.name}
                    </button>
                  ))}
                  {report.commandersAdded.map((c) => (
                    <button
                      key={`cmd-add-${c.name}`}
                      type="button"
                      onClick={() => onInspectCardFromDeck(c.name, report.sideB.data)}
                      className="rounded border border-emerald-500/40 bg-emerald-500/15 px-2.5 py-1 text-emerald-200 hover:border-amber-400"
                    >
                      + Commander: {c.name}
                    </button>
                  ))}
                </div>
              </div>
            )}

            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <div className="rounded-lg border border-rose-500/25 bg-[#0b1019] p-4">
                <h4 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-rose-300">
                  <MinusCircle className="h-4 w-4" />
                  Removed from {report.sideA.label} ({report.cardsRemoved.length})
                </h4>
                {report.cardsRemoved.length === 0 ? (
                  <p className="mt-2 text-xs text-slate-500">No mainboard cards removed.</p>
                ) : (
                  <div className="mt-2.5 flex max-h-60 flex-wrap gap-1.5 overflow-y-auto">
                    {report.cardsRemoved.map((card) => (
                      <button
                        key={`rem-${card.name}`}
                        type="button"
                        onClick={() => onInspectCardFromDeck(card.name, report.sideA.data)}
                        className="rounded border border-rose-500/35 bg-rose-500/10 px-2 py-1 text-xs text-rose-200 transition hover:border-amber-400"
                      >
                        -{card.deltaQuantity} {card.name}{" "}
                        <span className="font-mono text-[10px] opacity-75">
                          ({card.rawCmc})
                        </span>
                      </button>
                    ))}
                  </div>
                )}
              </div>

              <div className="rounded-lg border border-emerald-500/25 bg-[#0b1019] p-4">
                <h4 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-emerald-300">
                  <PlusCircle className="h-4 w-4" />
                  Added in {report.sideB.label} ({report.cardsAdded.length})
                </h4>
                {report.cardsAdded.length === 0 ? (
                  <p className="mt-2 text-xs text-slate-500">No mainboard cards added.</p>
                ) : (
                  <div className="mt-2.5 flex max-h-60 flex-wrap gap-1.5 overflow-y-auto">
                    {report.cardsAdded.map((card) => (
                      <button
                        key={`add-${card.name}`}
                        type="button"
                        onClick={() => onInspectCardFromDeck(card.name, report.sideB.data)}
                        className="rounded border border-emerald-500/35 bg-emerald-500/10 px-2 py-1 text-xs text-emerald-200 transition hover:border-amber-400"
                      >
                        +{card.deltaQuantity} {card.name}{" "}
                        <span className="font-mono text-[10px] opacity-75">
                          ({card.rawCmc})
                        </span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </section>

          {/* Strategy, Synergy & Combo Differences */}
          <section className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-sky-400">
                    Card Intelligence &amp; Lenses
                  </p>
                  <h3 className="mt-0.5 text-base font-semibold text-white">
                    Strategy &amp; Synergy Relationship Diff
                  </h3>
                </div>
                {report.intelligenceSummary.hasA && report.intelligenceSummary.hasB && (
                  <span className="font-mono text-xs text-slate-300">
                    Links: {report.intelligenceSummary.totalLinksA} -&gt;{" "}
                    {report.intelligenceSummary.totalLinksB}
                    {(report.intelligenceSummary.truncatedA ||
                      report.intelligenceSummary.truncatedB) &&
                      " (preview capped 120)"}
                  </span>
                )}
              </div>

              {report.strategies.length === 0 ? (
                <p className="mt-3 rounded border border-slate-800 bg-[#0b1019] p-3 text-xs text-slate-400">
                  No Card Intelligence strategy themes were detected on either deck.
                </p>
              ) : (
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full min-w-[360px] border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-800 font-mono text-[10px] uppercase text-slate-500">
                        <th className="py-1.5 pr-2">Archetype</th>
                        <th className="py-1.5 px-2">Change</th>
                        <th className="py-1.5 px-2 text-right">Direct (A -&gt; B)</th>
                        <th className="py-1.5 pl-2 text-right">Edges (A -&gt; B)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {report.strategies.map((s) => (
                        <tr key={s.archetype}>
                          <td className="py-2 pr-2 font-medium text-slate-200">
                            {formatArchetypeLabel(s.archetype)}
                          </td>
                          <td className="py-2 px-2">
                            <span
                              className={`rounded border px-1.5 py-0.5 font-mono text-[10px] uppercase ${
                                s.status === "gained"
                                  ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                                  : s.status === "lost"
                                    ? "border-rose-500/35 bg-rose-500/10 text-rose-300"
                                    : "border-slate-700 bg-slate-800/70 text-slate-300"
                              }`}
                            >
                              {s.status}
                            </span>
                          </td>
                          <td className="py-2 px-2 text-right font-mono text-slate-300">
                            {s.directSupportA} -&gt; {s.directSupportB}
                          </td>
                          <td className="py-2 pl-2 text-right font-mono text-slate-400">
                            {s.edgeCountA} -&gt; {s.edgeCountB}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="mt-3 grid gap-2.5 sm:grid-cols-2 text-xs">
                <div className="rounded border border-slate-800 bg-[#0b1019] p-3">
                  <span className="font-mono text-[10px] uppercase text-slate-400">
                    Lens Enablers / Payoffs Gained (B)
                  </span>
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {[
                      ...report.lensChanges.enablersAdded.map((n) => ({ n, role: "E" })),
                      ...report.lensChanges.payoffsAdded.map((n) => ({ n, role: "P" })),
                    ].length === 0 ? (
                      <span className="text-slate-500">None</span>
                    ) : (
                      [
                        ...report.lensChanges.enablersAdded.map((n) => ({ n, role: "Enabler" })),
                        ...report.lensChanges.payoffsAdded.map((n) => ({ n, role: "Payoff" })),
                      ].map((item) => (
                        <button
                          key={`lgain-${item.role}-${item.n}`}
                          type="button"
                          onClick={() => onInspectCardFromDeck(item.n, report.sideB.data)}
                          className="rounded border border-emerald-500/30 bg-emerald-500/10 px-1.5 py-0.5 text-[11px] text-emerald-200 hover:border-amber-400"
                        >
                          +{item.n} ({item.role})
                        </button>
                      ))
                    )}
                  </div>
                </div>

                <div className="rounded border border-slate-800 bg-[#0b1019] p-3">
                  <span className="font-mono text-[10px] uppercase text-slate-400">
                    Anti-Synergy Changes
                  </span>
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {report.lensChanges.antiSynergiesRemoved.length === 0 &&
                    report.lensChanges.antiSynergiesAdded.length === 0 ? (
                      <span className="text-slate-500">No changes</span>
                    ) : (
                      <>
                        {report.lensChanges.antiSynergiesRemoved.map((n) => (
                          <button
                            key={`arem-${n}`}
                            type="button"
                            onClick={() => onInspectCardFromDeck(n, report.sideA.data)}
                            className="rounded border border-emerald-500/30 bg-emerald-500/10 px-1.5 py-0.5 text-[11px] text-emerald-200 hover:border-amber-400"
                          >
                            Cut Flag: {n}
                          </button>
                        ))}
                        {report.lensChanges.antiSynergiesAdded.map((n) => (
                          <button
                            key={`aadd-${n}`}
                            type="button"
                            onClick={() => onInspectCardFromDeck(n, report.sideB.data)}
                            className="rounded border border-rose-500/35 bg-rose-500/10 px-1.5 py-0.5 text-[11px] text-rose-200 hover:border-amber-400"
                          >
                            New Flag: {n}
                          </button>
                        ))}
                      </>
                    )}
                  </div>
                </div>
              </div>
            </div>

            {/* Combo Detection Diff */}
            <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-amber-400">
                    Commander Spellbook Diff
                  </p>
                  <h3 className="mt-0.5 text-base font-semibold text-white">
                    Exact &amp; Near-Combo Changes
                  </h3>
                </div>
                <span className="font-mono text-xs text-slate-200">
                  Exact: {report.combos.exactTotalA} -&gt; {report.combos.exactTotalB}
                </span>
              </div>

              <div className="mt-3 grid grid-cols-4 gap-2 font-mono text-xs">
                {[
                  { label: "2-Card", delta: report.combos.twoCardDelta },
                  { label: "3-Card", delta: report.combos.threeCardDelta },
                  { label: "4+-Card", delta: report.combos.fourPlusDelta },
                  { label: "Near", delta: report.combos.nearDelta },
                ].map((c) => (
                  <div
                    key={c.label}
                    className="rounded border border-slate-800 bg-[#0b1019] px-2.5 py-2"
                  >
                    <span className="block text-[10px] text-slate-500">{c.label}</span>
                    <span
                      className={
                        c.delta > 0
                          ? "font-semibold text-amber-300"
                          : c.delta < 0
                            ? "font-semibold text-sky-300"
                            : "text-slate-400"
                      }
                    >
                      {c.delta > 0 ? "+" : ""}
                      {c.delta}
                    </span>
                  </div>
                ))}
              </div>

              <div className="mt-3 space-y-2.5">
                {report.combos.addedExact.length === 0 && report.combos.removedExact.length === 0 ? (
                  <p className="rounded border border-slate-800 bg-[#0b1019] p-3 text-xs text-slate-400">
                    Both decks share identical exact Spellbook combo IDs.
                  </p>
                ) : (
                  <>
                    {report.combos.addedExact.map((combo) => (
                      <div
                        key={`cadd-${combo.id}`}
                        className="rounded-lg border border-emerald-500/30 bg-[#0b1019] p-3 text-xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-mono text-[11px] font-semibold text-emerald-300">
                            + Gained {combo.piece_count}-Card Combo (#{combo.id})
                          </span>
                          {combo.produces.length > 0 && (
                            <span className="text-[11px] text-slate-400">
                              {combo.produces[0]}
                            </span>
                          )}
                        </div>
                        <div className="mt-1.5 flex flex-wrap gap-1.5">
                          {combo.pieces.map((p) => (
                            <button
                              key={`${combo.id}-${p.name}`}
                              type="button"
                              onClick={() => onInspectCardFromDeck(p.name, report.sideB.data)}
                              className="rounded border border-slate-700 bg-[#0f1520] px-2 py-0.5 text-[11px] text-slate-200 hover:border-amber-400"
                            >
                              {p.name}
                            </button>
                          ))}
                        </div>
                      </div>
                    ))}
                    {report.combos.removedExact.map((combo) => (
                      <div
                        key={`crem-${combo.id}`}
                        className="rounded-lg border border-rose-500/30 bg-[#0b1019] p-3 text-xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-mono text-[11px] font-semibold text-rose-300">
                            - Removed {combo.piece_count}-Card Combo (#{combo.id})
                          </span>
                          {combo.produces.length > 0 && (
                            <span className="text-[11px] text-slate-400">
                              {combo.produces[0]}
                            </span>
                          )}
                        </div>
                        <div className="mt-1.5 flex flex-wrap gap-1.5">
                          {combo.pieces.map((p) => (
                            <button
                              key={`${combo.id}-${p.name}`}
                              type="button"
                              onClick={() => onInspectCardFromDeck(p.name, report.sideA.data)}
                              className="rounded border border-slate-700 bg-[#0f1520] px-2 py-0.5 text-[11px] text-slate-200 hover:border-amber-400"
                            >
                              {p.name}
                            </button>
                          ))}
                        </div>
                      </div>
                    ))}
                  </>
                )}
              </div>
            </div>
          </section>

          {/* Simulation Metrics & Mana Curve Diff */}
          <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3.5">
              <div>
                <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-emerald-400">
                  Goldfish Simulation Comparison
                </p>
                <h3 className="mt-0.5 text-base font-semibold text-white">
                  Mana Development, Keepability &amp; Reach Timing (Unopposed)
                </h3>
              </div>
              <span className="inline-flex items-center gap-1.5 font-mono text-xs text-slate-400">
                <Layers className="h-3.5 w-3.5 text-emerald-400" />
                {report.simulation.hasA && report.simulation.hasB
                  ? `${report.simulation.iterationsA} vs ${report.simulation.iterationsB} runs`
                  : "Partial / Static Analysis Only"}
              </span>
            </div>

            {!report.simulation.hasA && !report.simulation.hasB ? (
              <p className="mt-4 rounded-lg border border-amber-500/35 bg-[#0b1019] p-4 text-xs text-amber-200">
                Neither deck completed Goldfish simulation (both used Static Analysis Only).
                Simulated differences report Unknown.
              </p>
            ) : (
              <div className="mt-4 grid gap-4 lg:grid-cols-12">
                <div className="overflow-x-auto lg:col-span-7">
                  <table className="w-full min-w-[440px] border-collapse text-left font-mono text-xs">
                    <thead>
                      <tr className="border-b border-slate-800 text-[10px] uppercase text-slate-500">
                        <th className="py-2 pr-2 font-sans">Metric</th>
                        <th className="py-2 px-2 text-right text-amber-300">Deck A</th>
                        <th className="py-2 px-2 text-right text-sky-300">Deck B</th>
                        <th className="py-2 pl-2 text-right">Delta (B - A)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {report.simulation.metricRows.map((row) => (
                        <tr key={row.key} className="hover:bg-[#0b1019]/70">
                          <td className="py-2 pr-2 font-sans text-slate-200">{row.label}</td>
                          <td className="py-2 px-2 text-right text-slate-300">
                            {formatSimCell(row, "A")}
                          </td>
                          <td className="py-2 px-2 text-right text-slate-300">
                            {formatSimCell(row, "B")}
                          </td>
                          <td className="py-2 pl-2 text-right font-semibold text-white">
                            {formatSimDelta(row)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="lg:col-span-5">
                  <p className="mb-2 text-xs font-medium text-slate-300">
                    Mean Available Mana Comparison (T1–T10)
                  </p>
                  <div className="h-64 w-full rounded-lg border border-slate-800 bg-[#0b1019] p-3">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={report.simulation.turnOverlay}
                        margin={{ top: 8, right: 8, left: -18, bottom: 2 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                        <XAxis
                          dataKey="turn"
                          tickFormatter={(v) => `T${v}`}
                          stroke="#94a3b8"
                          tick={{ fill: "#94a3b8", fontSize: 11 }}
                        />
                        <YAxis
                          allowDecimals={false}
                          stroke="#94a3b8"
                          tick={{ fill: "#64748b", fontSize: 11 }}
                        />
                        <Tooltip
                          contentStyle={{
                            backgroundColor: "#0b1019",
                            borderColor: "#334155",
                            borderRadius: "8px",
                            color: "#f8fafc",
                            fontSize: "12px",
                          }}
                        />
                        <Legend wrapperStyle={{ fontSize: "11px" }} />
                        <Line
                          type="monotone"
                          dataKey="avgA"
                          name={`A: ${report.sideA.label}`}
                          stroke="#f59e0b"
                          strokeWidth={2}
                          dot={false}
                        />
                        <Line
                          type="monotone"
                          dataKey="avgB"
                          name={`B: ${report.sideB.label}`}
                          stroke="#38bdf8"
                          strokeWidth={2}
                          dot={false}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>
            )}

            {report.simulation.eventComparisons.length > 0 && (
              <div className="mt-5 border-t border-slate-800/80 pt-4">
                <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-mono text-[10px] uppercase tracking-wider text-sky-400">
                      Fixed-Horizon EventCurve Checkpoints &amp; 95% Wilson CIs
                    </p>
                    <p className="text-[11px] text-slate-400">
                      Compares cumulative turn milestones with sampling intervals (Monte Carlo error
                      only).
                    </p>
                  </div>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[520px] border-collapse text-left font-mono text-xs">
                    <thead>
                      <tr className="border-b border-slate-800 text-[10px] uppercase text-slate-500">
                        <th className="py-2 pr-2 font-sans">Checkpoint</th>
                        <th className="py-2 px-2 text-right text-amber-300">Deck A [95% CI]</th>
                        <th className="py-2 px-2 text-right text-sky-300">Deck B [95% CI]</th>
                        <th className="py-2 px-2 text-right">Delta (B - A)</th>
                        <th className="py-2 pl-2 text-right font-sans">CI Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {report.simulation.eventComparisons.map((cp) => (
                        <tr key={`${cp.eventKey}-t${cp.turn}`} className="hover:bg-[#0b1019]/70">
                          <td className="py-2 pr-2 font-sans text-slate-200">
                            {cp.eventLabel} by T{cp.turn}
                          </td>
                          <td className="py-2 px-2 text-right text-slate-300">
                            {cp.metricA
                              ? `${formatSimRate(cp.metricA.rate)} (${formatEventCheckpointRange(cp.metricA)})`
                              : "Unknown"}
                          </td>
                          <td className="py-2 px-2 text-right text-slate-300">
                            {cp.metricB
                              ? `${formatSimRate(cp.metricB.rate)} (${formatEventCheckpointRange(cp.metricB)})`
                              : "Unknown"}
                          </td>
                          <td className="py-2 px-2 text-right font-semibold text-white">
                            {cp.delta !== null
                              ? `${cp.delta > 0 ? "+" : ""}${(cp.delta * 100).toFixed(1)} pp`
                              : "—"}
                          </td>
                          <td className="py-2 pl-2 text-right font-sans">
                            {cp.intervalsOverlap === null ? (
                              <span className="rounded border border-slate-700 bg-slate-800/70 px-1.5 py-0.5 text-[10px] text-slate-400">
                                Single-sided
                              </span>
                            ) : cp.intervalsOverlap ? (
                              <span
                                title={cp.interpretationNote}
                                className="rounded border border-amber-500/35 bg-amber-500/10 px-1.5 py-0.5 text-[10px] text-amber-300"
                              >
                                CIs Overlap (Sampling Noise)
                              </span>
                            ) : (
                              <span
                                title={cp.interpretationNote}
                                className="rounded border border-emerald-500/35 bg-emerald-500/10 px-1.5 py-0.5 text-[10px] text-emerald-300"
                              >
                                Separated CIs
                              </span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
