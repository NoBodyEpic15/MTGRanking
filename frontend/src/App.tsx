import {
  Activity,
  Database,
  FileSpreadsheet,
  Gauge,
  GitCompare,
  History,
  Layers,
  LayoutDashboard,
  List,
  Loader2,
  Network,
  RefreshCw,
  X,
} from "lucide-react";
import { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from "react";

import { CommanderLensCard } from "./components/CommanderLensCard";
import { ImportPanel, type RestoredDeckDraft } from "./components/ImportPanel";
import { InspectorTabs } from "./components/InspectorTabs";
import { ScoreHeroBanner } from "./components/ScoreHeroBanner";
import { ViewErrorBoundary } from "./components/ViewErrorBoundary";
import { ApiRequestError, analyzeDeckCached, fetchHealth, fetchSamples } from "./lib/api";
import { type BackendConnectionState, wakeBackendWithRetry } from "./lib/backendHealth";
import type { DecklistFilterMode } from "./lib/cards";
import type { ComparisonSideInput } from "./lib/deckCompare";
import {
  type DeckSnapshot,
  clearAllSnapshots,
  deleteSnapshot,
  deriveDefaultDeckName,
  getSnapshotCommanderKey,
  loadSnapshots,
  mergeImportedSnapshots,
  parseImportedSnapshotsJson,
  reconstructDecklistText,
  saveSnapshot,
  suggestNextVersionName,
  updateSnapshotMeta,
} from "./lib/historyStorage";
import { splitStrategies } from "./lib/intelligence";
import { summarizeModeledInputs } from "./lib/simulation";
import {
  type WipeLogEntry,
  clearWipeLogs,
  loadWipeLogs,
  saveWipeLogs,
} from "./lib/wipeLogger";
import type {
  DeckAnalyzeRequest,
  DeckAnalyzeResponse,
  HealthResponse,
  PillarKey,
  SampleDeckSummary,
} from "./types/api";

const StrengthsWatchoutsCard = lazy(() =>
  import("./components/AnalysisExplainabilityPanel").then((m) => ({
    default: m.StrengthsWatchoutsCard,
  })),
);
const AnalysisCoverageAccordion = lazy(() =>
  import("./components/AnalysisExplainabilityPanel").then((m) => ({
    default: m.AnalysisCoverageAccordion,
  })),
);
const StrategyIntelligenceCard = lazy(() =>
  import("./components/StrategyIntelligenceCard").then((m) => ({
    default: m.StrategyIntelligenceCard,
  })),
);
const SynergyExplorer = lazy(() =>
  import("./components/SynergyExplorer").then((m) => ({
    default: m.SynergyExplorer,
  })),
);
const SimulationExplorer = lazy(() =>
  import("./components/SimulationExplorer").then((m) => ({
    default: m.SimulationExplorer,
  })),
);
const DeckHistoryView = lazy(() =>
  import("./components/DeckHistoryView").then((m) => ({
    default: m.DeckHistoryView,
  })),
);
const DeckComparisonView = lazy(() =>
  import("./components/DeckComparisonView").then((m) => ({
    default: m.DeckComparisonView,
  })),
);
const BoardwipeLoggerView = lazy(() =>
  import("./components/BoardwipeLoggerView").then((m) => ({
    default: m.BoardwipeLoggerView,
  })),
);
const DeckBreakdownRadarCard = lazy(() =>
  import("./components/ChartsSection").then((m) => ({
    default: m.DeckBreakdownRadarCard,
  })),
);
const ManaCurveAndFixingSection = lazy(() =>
  import("./components/ChartsSection").then((m) => ({
    default: m.ManaCurveAndFixingSection,
  })),
);
const DecklistExplorer = lazy(() =>
  import("./components/DecklistExplorer").then((m) => ({ default: m.DecklistExplorer })),
);
const TransparentMathDrawer = lazy(() =>
  import("./components/TransparentMathDrawer").then((m) => ({
    default: m.TransparentMathDrawer,
  })),
);
const CardInspectorDrawer = lazy(() =>
  import("./components/CardInspectorDrawer").then((m) => ({
    default: m.CardInspectorDrawer,
  })),
);

type WorkspaceTab =
  | "summary"
  | "decklist"
  | "mana"
  | "synergy"
  | "compare_history"
  | "wipe_logger";
type SynergySubTab = "combos" | "explorer" | "themes";
type CompareSubTab = "history" | "compare";

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [backendState, setBackendState] = useState<BackendConnectionState>("connecting");
  const [wakeProgress, setWakeProgress] = useState<{
    attempt: number;
    maxAttempts: number;
  } | null>(null);
  const [analyzingRetryNotice, setAnalyzingRetryNotice] = useState<string | null>(null);
  const [sampleModeNoticeDismissed, setSampleModeNoticeDismissed] = useState(false);

  const [samples, setSamples] = useState<SampleDeckSummary[]>([]);
  const [samplesLoading, setSamplesLoading] = useState(true);

  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [activeSampleId, setActiveSampleId] = useState<string | null>(null);
  const [analysisData, setAnalysisData] = useState<DeckAnalyzeResponse | null>(null);
  const [lastSubmittedDecklistText, setLastSubmittedDecklistText] = useState<string | null>(null);
  const [lastRunMeta, setLastRunMeta] = useState<{
    req: DeckAnalyzeRequest;
    sampleId: string | null;
    fromCache: boolean;
    elapsedMs: number;
  } | null>(null);

  const [snapshots, setSnapshots] = useState<DeckSnapshot[]>(() => loadSnapshots());
  const [wipeLogs, setWipeLogs] = useState<WipeLogEntry[]>(() => loadWipeLogs());
  const [activeSnapshotId, setActiveSnapshotId] = useState<string | null>(null);
  const [snapshotNotice, setSnapshotNotice] = useState<string | null>(null);
  const [storageError, setStorageError] = useState<string | null>(null);
  const [restoredDraft, setRestoredDraft] = useState<RestoredDeckDraft | null>(null);
  const [comparisonSeed, setComparisonSeed] = useState<{
    sideA: ComparisonSideInput;
    sideB: ComparisonSideInput;
  } | null>(null);

  const [errorBanner, setErrorBanner] = useState<{
    code: string;
    message: string;
    isMoxfieldBlock: boolean;
  } | null>(null);
  const [forcePasteTrigger, setForcePasteTrigger] = useState(0);

  const [activeView, setActiveView] = useState<WorkspaceTab>("summary");
  const [synergySubTab, setSynergySubTab] = useState<SynergySubTab>("combos");
  const [compareSubTab, setCompareSubTab] = useState<CompareSubTab>("history");
  const [importExpanded, setImportExpanded] = useState(true);
  const [decklistFilterOverride, setDecklistFilterOverride] = useState<{
    mode: DecklistFilterMode;
    nonce: number;
  } | null>(null);
  const [synergyFocusCard, setSynergyFocusCard] = useState<string | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [selectedPillarKey, setSelectedPillarKey] = useState<PillarKey>("effective_speed");
  const [inspectedCardContext, setInspectedCardContext] = useState<{
    cardName: string;
    data: DeckAnalyzeResponse;
  } | null>(null);
  const connectAbortRef = useRef<AbortController | null>(null);

  const connectBackend = useCallback(() => {
    connectAbortRef.current?.abort();
    const controller = new AbortController();
    connectAbortRef.current = controller;

    setBackendState("connecting");
    setWakeProgress(null);
    setHealthError(null);
    setSamplesLoading(true);

    wakeBackendWithRetry(() => fetchHealth(controller.signal), {
      signal: controller.signal,
      onAttempt: ({ attempt, maxAttempts }) => {
        setBackendState("waking");
        setWakeProgress({ attempt, maxAttempts });
      },
    })
      .then((data) => {
        if (controller.signal.aborted) return;
        setHealth(data);
        setHealthError(null);
        setBackendState("online");
        setWakeProgress(null);
        return fetchSamples(controller.signal).then((res) => {
          if (!controller.signal.aborted) {
            setSamples(res.samples);
          }
        });
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const msg = err instanceof Error ? err.message : "Failed to reach MTGRanking API.";
        setHealthError(msg);
        setBackendState("offline");
        setWakeProgress(null);
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setSamplesLoading(false);
        }
      });
  }, []);

  useEffect(() => {
    connectBackend();
    return () => {
      connectAbortRef.current?.abort();
    };
  }, [connectBackend]);

  function handleSaveWipeLog(entry: WipeLogEntry) {
    setWipeLogs((prev) => {
      const exists = prev.some((e) => e.id === entry.id);
      const next = exists ? prev.map((e) => (e.id === entry.id ? entry : e)) : [entry, ...prev];
      saveWipeLogs(next);
      return next;
    });
  }

  function handleDeleteWipeLog(id: string) {
    setWipeLogs((prev) => {
      const next = prev.filter((e) => e.id !== id);
      saveWipeLogs(next);
      return next;
    });
  }

  function handleImportWipeLogs(imported: WipeLogEntry[]) {
    setWipeLogs((prev) => {
      const seenKeys = new Set(prev.map((e) => `${e.game_id.trim()}::${e.wipe_event_num}`));
      const merged = [...prev];
      for (const item of imported) {
        const key = `${item.game_id.trim()}::${item.wipe_event_num}`;
        if (!seenKeys.has(key)) {
          seenKeys.add(key);
          merged.push(item);
        }
      }
      saveWipeLogs(merged);
      return merged;
    });
  }

  function handleClearWipeLogs() {
    clearWipeLogs();
    setWipeLogs([]);
  }

  async function runAnalysis(
    req: DeckAnalyzeRequest,
    sampleId: string | null = null,
    options?: { forceRefresh?: boolean },
  ) {
    setIsAnalyzing(true);
    setAnalyzingRetryNotice(null);
    setActiveSampleId(sampleId);
    setActiveSnapshotId(null);
    setSnapshotNotice(null);
    setErrorBanner(null);
    setInspectedCardContext(null);
    setSynergyFocusCard(null);
    setDecklistFilterOverride(null);
    setActiveView("summary");
    setLastSubmittedDecklistText(req.decklist_text?.trim() ? req.decklist_text : null);

    try {
      const { data, fromCache, elapsedMs } = await analyzeDeckCached(req, {
        ...options,
        onColdStartRetry: () => {
          setAnalyzingRetryNotice(
            "Server is waking up from sleep — retrying analysis automatically...",
          );
        },
      });
      setAnalysisData(data);
      setLastRunMeta({ req, sampleId, fromCache, elapsedMs });
      setImportExpanded(false);
    } catch (err) {
      setImportExpanded(true);
      if (err instanceof ApiRequestError) {
        const isMoxfieldBlock =
          err.detail?.code === "MOXFIELD_CLOUDFLARE_BLOCKED" ||
          err.detail?.fallback_action === "paste_plain_text";
        setErrorBanner({
          code: err.detail?.code ?? `HTTP_${err.status}`,
          message: err.detail?.message ?? err.message,
          isMoxfieldBlock,
        });
        if (isMoxfieldBlock) {
          setForcePasteTrigger((n) => n + 1);
        }
      } else {
        setErrorBanner({
          code: "NETWORK_ERROR",
          message: err instanceof Error ? err.message : "Failed to reach MTGRanking API.",
          isMoxfieldBlock: false,
        });
      }
    } finally {
      setAnalyzingRetryNotice(null);
      setIsAnalyzing(false);
    }
  }

  function handleSaveCurrentSnapshot({
    versionName,
    notes,
  }: {
    versionName: string;
    notes: string;
  }): boolean {
    if (!analysisData) return false;
    setStorageError(null);
    try {
      const result = saveSnapshot({
        deckName: deriveDefaultDeckName(analysisData),
        versionName,
        notes,
        engineVersion: analysisData.engine_version ?? health?.version ?? null,
        formulaVersion: analysisData.formula_version ?? null,
        decklistText: lastSubmittedDecklistText ?? reconstructDecklistText(analysisData),
        response: analysisData,
      });
      setSnapshots(result.snapshots);
      setActiveSnapshotId(result.snapshot.id);
      setSnapshotNotice(
        `Saved snapshot "${result.snapshot.deckName}" (${result.snapshot.versionName}) locally.${
          result.trimmedOldest ? " Oldest entry trimmed at 50-snapshot cap." : ""
        }`,
      );
      return true;
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Unable to save local snapshot.";
      setStorageError(msg);
      setSnapshotNotice(null);
      return false;
    }
  }

  function handleLoadSnapshot(snapshot: DeckSnapshot) {
    setErrorBanner(null);
    setInspectedCardContext(null);
    setSynergyFocusCard(null);
    setDecklistFilterOverride(null);
    setSnapshotNotice(null);
    setLastRunMeta(null);
    setActiveSampleId(snapshot.response.sample_deck_id ?? null);
    setActiveSnapshotId(snapshot.id);
    setLastSubmittedDecklistText(snapshot.decklistText);
    setAnalysisData(snapshot.response);
    setActiveView("summary");
    setImportExpanded(false);
  }

  function handleRestoreToEditor(snapshot: DeckSnapshot) {
    setRestoredDraft({
      nonce: Date.now(),
      decklistText: snapshot.decklistText || reconstructDecklistText(snapshot.response),
      deckName: snapshot.deckName,
      commanders: snapshot.response.commanders.map((c) => c.name ?? c.input_name),
    });
    setImportExpanded(true);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function handleUpdateSnapshot(
    id: string,
    updates: { deckName?: string; versionName?: string; notes?: string },
  ) {
    setStorageError(null);
    try {
      setSnapshots(updateSnapshotMeta(id, updates));
    } catch (err) {
      setStorageError(err instanceof Error ? err.message : "Unable to update snapshot.");
    }
  }

  function handleDeleteSnapshot(id: string) {
    setStorageError(null);
    try {
      setSnapshots(deleteSnapshot(id));
      if (activeSnapshotId === id) {
        setActiveSnapshotId(null);
      }
    } catch (err) {
      setStorageError(err instanceof Error ? err.message : "Unable to delete snapshot.");
    }
  }

  function handleClearAllSnapshots() {
    setStorageError(null);
    setSnapshots(clearAllSnapshots());
    setActiveSnapshotId(null);
  }

  function handleImportSnapshotsJson(rawJson: string): {
    importedCount: number;
    skippedCount: number;
  } {
    setStorageError(null);
    const { imported, skippedCount } = parseImportedSnapshotsJson(rawJson, snapshots);
    const merged = mergeImportedSnapshots(imported);
    setSnapshots(merged.snapshots);
    return { importedCount: imported.length, skippedCount };
  }

  function handleCompareSnapshots(snapA: DeckSnapshot, snapB: DeckSnapshot) {
    setComparisonSeed({
      sideA: {
        label: `${snapA.deckName} (${snapA.versionName})`,
        engineVersion: snapA.engineVersion ?? snapA.response.engine_version ?? null,
        formulaVersion: snapA.formulaVersion ?? snapA.response.formula_version ?? null,
        data: snapA.response,
      },
      sideB: {
        label: `${snapB.deckName} (${snapB.versionName})`,
        engineVersion: snapB.engineVersion ?? snapB.response.engine_version ?? null,
        formulaVersion: snapB.formulaVersion ?? snapB.response.formula_version ?? null,
        data: snapB.response,
      },
    });
    setCompareSubTab("compare");
    setActiveView("compare_history");
  }

  function handleCompareVsActive(snap: DeckSnapshot) {
    if (!analysisData) return;
    setComparisonSeed({
      sideA: {
        label: `${snap.deckName} (${snap.versionName})`,
        engineVersion: snap.engineVersion ?? snap.response.engine_version ?? null,
        formulaVersion: snap.formulaVersion ?? snap.response.formula_version ?? null,
        data: snap.response,
      },
      sideB: {
        label: `${deriveDefaultDeckName(analysisData)} (Active)`,
        engineVersion: analysisData.engine_version ?? health?.version ?? null,
        formulaVersion: analysisData.formula_version ?? null,
        data: analysisData,
      },
    });
    setCompareSubTab("compare");
    setActiveView("compare_history");
  }

  function handleInspectPillar(key?: PillarKey) {
    if (key) {
      setSelectedPillarKey(key);
    } else if (analysisData?.analysis.pillars.length) {
      setSelectedPillarKey(analysisData.analysis.pillars[0].key);
    }
    setInspectedCardContext(null);
    setDrawerOpen(true);
  }

  function handleInspectCard(cardName: string) {
    if (!analysisData) return;
    setDrawerOpen(false);
    setInspectedCardContext({ cardName, data: analysisData });
  }

  function handleInspectCardFromDeck(cardName: string, data: DeckAnalyzeResponse) {
    setDrawerOpen(false);
    setInspectedCardContext({ cardName, data });
  }

  function handleExploreSynergyCard(cardName?: string) {
    setDrawerOpen(false);
    setInspectedCardContext(null);
    setSynergyFocusCard(cardName ?? null);
    setSynergySubTab("explorer");
    setActiveView("synergy");
  }

  function handleOpenDetectedThemes() {
    setDrawerOpen(false);
    setInspectedCardContext(null);
    setSynergySubTab("themes");
    setActiveView("synergy");
  }

  function handleJumpToGameChangers() {
    setDrawerOpen(false);
    setInspectedCardContext(null);
    setDecklistFilterOverride({ mode: "game_changers", nonce: Date.now() });
    setActiveView("decklist");
  }

  const activeSnapshot = activeSnapshotId
    ? snapshots.find((s) => s.id === activeSnapshotId) ?? null
    : null;

  const allDeckCards = useMemo(
    () => (analysisData ? [...analysisData.commanders, ...analysisData.mainboard] : []),
    [analysisData],
  );

  const totalCardCount = useMemo(
    () => allDeckCards.reduce((sum, card) => sum + card.quantity, 0),
    [allDeckCards],
  );

  const commanderThemes = useMemo(
    () => (analysisData?.intelligence ? splitStrategies(analysisData.intelligence).commanderThemes : []),
    [analysisData],
  );

  const modeledInputs = useMemo(
    () => (analysisData ? summarizeModeledInputs(analysisData) : null),
    [analysisData],
  );

  const comboCardNames = useMemo(() => {
    if (!analysisData) return [];
    return Array.from(
      new Set(
        [
          ...analysisData.combos.two_card_combos,
          ...analysisData.combos.three_card_combos,
          ...analysisData.combos.four_plus_card_combos,
        ].flatMap((entry) => entry.pieces.filter((p) => p.is_in_deck).map((p) => p.name)),
      ),
    );
  }, [analysisData]);

  const suggestedVersionName = analysisData
    ? suggestNextVersionName(
        snapshots,
        deriveDefaultDeckName(analysisData),
        getSnapshotCommanderKey(analysisData),
      )
    : "v1";

  const synergyTabBadge = analysisData
    ? analysisData.combos.total_exact_combos > 0
      ? `${analysisData.combos.total_exact_combos} ${
          analysisData.combos.total_exact_combos === 1 ? "combo" : "combos"
        }`
      : analysisData.intelligence
        ? `${analysisData.intelligence.total_links} ${
            analysisData.intelligence.total_links === 1 ? "link" : "links"
          }`
        : "0"
    : "0";

  return (
    <div className="min-h-screen bg-[#080c12] text-slate-100">
      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#080c12]/90 backdrop-blur print:hidden">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2.5 px-3 py-3 sm:gap-4 sm:px-6 sm:py-3.5">
          <div className="flex min-w-0 items-center gap-2.5 sm:gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-amber-500/35 bg-amber-500/10 text-amber-300">
              <Layers className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <h1 className="truncate text-base font-semibold tracking-tight text-white sm:text-lg">
                MTGRanking
              </h1>
              <p className="truncate text-[11px] text-slate-400">
                Commander (EDH) Deck Analyzer
              </p>
            </div>
          </div>

          <div className="flex max-w-full flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => {
                if (activeView === "compare_history" && compareSubTab === "compare" && analysisData) {
                  setActiveView("summary");
                } else {
                  setCompareSubTab("compare");
                  setActiveView("compare_history");
                }
              }}
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                activeView === "compare_history" && compareSubTab === "compare"
                  ? "border-sky-500/50 bg-sky-500/15 text-sky-200"
                  : "border-slate-800 bg-[#0f1520] text-slate-300 hover:border-slate-700 hover:text-white"
              }`}
            >
              <GitCompare className="h-3.5 w-3.5 text-sky-400" />
              <span>Compare</span>
            </button>

            <button
              type="button"
              onClick={() => {
                if (activeView === "compare_history" && compareSubTab === "history" && analysisData) {
                  setActiveView("summary");
                } else {
                  setCompareSubTab("history");
                  setActiveView("compare_history");
                }
              }}
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                activeView === "compare_history" && compareSubTab === "history"
                  ? "border-amber-500/50 bg-amber-500/15 text-amber-200"
                  : "border-slate-800 bg-[#0f1520] text-slate-300 hover:border-slate-700 hover:text-white"
              }`}
            >
              <History className="h-3.5 w-3.5 text-amber-400" />
              <span>History</span>
              <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-200">
                {snapshots.length}
              </span>
            </button>

            <button
              type="button"
              onClick={() =>
                setActiveView(activeView === "wipe_logger" ? "summary" : "wipe_logger")
              }
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                activeView === "wipe_logger"
                  ? "border-emerald-500/50 bg-emerald-500/15 text-emerald-200"
                  : "border-slate-800 bg-[#0f1520] text-slate-300 hover:border-slate-700 hover:text-white"
              }`}
            >
              <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-400" />
              <span>Wipe Log</span>
              <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-200">
                {wipeLogs.length}
              </span>
            </button>

            <div className="flex max-w-full flex-wrap items-center gap-2 rounded-full border border-slate-800 bg-[#0f1520] px-2.5 py-1.5 text-xs sm:px-3">
              <Activity className="h-3.5 w-3.5 shrink-0 text-amber-400" />
              {backendState === "online" && health ? (
                <span className="flex flex-wrap items-center gap-1.5 text-slate-200 sm:gap-2">
                  <span className="h-2 w-2 shrink-0 rounded-full bg-emerald-400" />
                  <span className="hidden sm:inline">Engine</span> v{health.version}
                  <span className="text-slate-600">|</span>
                  <Database className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                  {health.database === "connected" ? (
                    <span className="font-mono text-[11px] text-emerald-300">connected</span>
                  ) : (
                    <span className="font-mono text-[11px] text-amber-300">sample-only</span>
                  )}
                </span>
              ) : backendState === "waking" ? (
                <span className="flex items-center gap-1.5 text-sky-300">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  <span>
                    Waking server ({wakeProgress?.attempt ?? 1}/{wakeProgress?.maxAttempts ?? 6})...
                  </span>
                </span>
              ) : backendState === "offline" ? (
                <span
                  title={healthError ?? undefined}
                  className="flex items-center gap-2 text-amber-300"
                >
                  <span className="h-2 w-2 rounded-full bg-amber-400" />
                  <span>Engine offline</span>
                  <button
                    type="button"
                    onClick={connectBackend}
                    className="rounded border border-amber-400/40 bg-amber-500/10 px-1.5 py-0.5 text-[10px] font-medium text-amber-200 hover:bg-amber-500/20"
                  >
                    Retry
                  </button>
                </span>
              ) : (
                <span className="text-slate-400">Connecting...</span>
              )}
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-3 py-5 sm:px-6 sm:py-8">
        {backendState === "waking" && (
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-sky-500/35 bg-sky-500/10 px-4 py-2.5 text-xs text-sky-100 print:hidden">
            <div className="flex items-center gap-2">
              <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin text-sky-300" />
              <span>
                Waking up the analysis server (free hosting sleeps after 15 min idle, usually ready
                in 15–45s)... Checking automatically (attempt {wakeProgress?.attempt ?? 1}/
                {wakeProgress?.maxAttempts ?? 6}).
              </span>
            </div>
          </div>
        )}

        {backendState === "online" &&
          health &&
          health.database !== "connected" &&
          !sampleModeNoticeDismissed && (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-100 print:hidden">
              <span>
                <strong className="font-semibold text-amber-200">Sample-deck mode:</strong>{" "}
                built-in sample decks work right away. Connect Supabase (
                <code className="font-mono text-[11px] text-amber-200">DATABASE_URL</code>) on the
                backend to analyze any custom Commander deck.
              </span>
              <button
                type="button"
                aria-label="Dismiss sample-deck notice"
                onClick={() => setSampleModeNoticeDismissed(true)}
                className="rounded p-1 text-amber-200/80 hover:bg-amber-500/20 hover:text-amber-100"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          )}

        {!(activeView === "wipe_logger" && !analysisData) && (
          <div className="print:hidden">
            <ImportPanel
              samples={samples}
              samplesLoading={samplesLoading}
              isAnalyzing={isAnalyzing}
              activeSampleId={activeSampleId}
              errorBanner={errorBanner}
              onClearError={() => setErrorBanner(null)}
              forcePasteTrigger={forcePasteTrigger}
              restoredDraft={restoredDraft}
              collapsed={Boolean(analysisData) && !importExpanded && !errorBanner}
              hasActiveDeck={Boolean(analysisData)}
              activeDeckTitle={analysisData ? deriveDefaultDeckName(analysisData) : null}
              onExpand={() => setImportExpanded(true)}
              onCollapse={() => setImportExpanded(false)}
              onAnalyzeText={({ decklistText, deckName, commanderOverrides }) =>
                runAnalysis({
                  decklist_text: decklistText,
                  deck_name: deckName,
                  commander_overrides: commanderOverrides,
                })
              }
              onAnalyzeUrl={({ url, deckName, commanderOverrides }) =>
                runAnalysis({
                  url,
                  deck_name: deckName,
                  commander_overrides: commanderOverrides,
                })
              }
              onAnalyzeSample={(sampleId) => runAnalysis({ sample_deck_id: sampleId }, sampleId)}
            />
          </div>
        )}

        {isAnalyzing && (
          <div className="flex flex-col items-center justify-center gap-2 rounded-xl border border-slate-800 bg-[#0f1520] p-10 text-center text-sm text-slate-300">
            <div className="flex items-center gap-3">
              <Loader2 className="h-5 w-5 animate-spin text-amber-400" />
              <span>
                Loading cards, checking combos, evaluating commander strategy &amp; simulating solo
                opening hands...
              </span>
            </div>
            {analyzingRetryNotice && (
              <p className="text-xs text-sky-300">{analyzingRetryNotice}</p>
            )}
          </div>
        )}

        {!isAnalyzing && !analysisData && activeView === "wipe_logger" && (
          <ViewErrorBoundary viewName="Boardwipe Logger">
            <Suspense
              fallback={
                <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                  Loading boardwipe game logger...
                </div>
              }
            >
              <BoardwipeLoggerView
                entries={wipeLogs}
                activeDeck={null}
                onAddOrUpdate={handleSaveWipeLog}
                onDelete={handleDeleteWipeLog}
                onImportEntries={handleImportWipeLogs}
                onClearAll={handleClearWipeLogs}
                onBackToDeck={() => setActiveView("summary")}
              />
            </Suspense>
          </ViewErrorBoundary>
        )}

        {!isAnalyzing &&
          !analysisData &&
          activeView === "compare_history" &&
          compareSubTab === "history" && (
            <ViewErrorBoundary viewName="Deck History">
              <Suspense
                fallback={
                  <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                    Loading deck history...
                  </div>
                }
              >
                <DeckHistoryView
                  snapshots={snapshots}
                  currentEngineVersion={health?.version ?? null}
                  activeSnapshotId={activeSnapshotId}
                  storageError={storageError}
                  onLoadSnapshot={handleLoadSnapshot}
                  onRestoreToEditor={handleRestoreToEditor}
                  onUpdateSnapshot={handleUpdateSnapshot}
                  onDeleteSnapshot={handleDeleteSnapshot}
                  onClearAll={handleClearAllSnapshots}
                  onImportJson={handleImportSnapshotsJson}
                  onCompareSnapshots={handleCompareSnapshots}
                />
              </Suspense>
            </ViewErrorBoundary>
          )}

        {!isAnalyzing &&
          !analysisData &&
          activeView === "compare_history" &&
          compareSubTab === "compare" && (
            <ViewErrorBoundary viewName="Deck Comparison">
              <Suspense
                fallback={
                  <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                    Loading deck comparison...
                  </div>
                }
              >
                <DeckComparisonView
                  activeDeck={null}
                  activeDeckLabel={null}
                  currentEngineVersion={health?.version ?? null}
                  snapshots={snapshots}
                  samples={samples}
                  initialSideA={comparisonSeed?.sideA}
                  initialSideB={comparisonSeed?.sideB}
                  onInspectCardFromDeck={handleInspectCardFromDeck}
                />
              </Suspense>
            </ViewErrorBoundary>
          )}

        {!isAnalyzing && analysisData && (
          <div className="space-y-6">
            {activeSnapshot && (
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-sky-500/35 bg-sky-500/10 px-4 py-3 text-xs text-sky-100">
                <div className="flex flex-wrap items-center gap-2">
                  <History className="h-4 w-4 shrink-0 text-sky-300" />
                  <span>
                    Viewing saved snapshot{" "}
                    <strong className="text-white">{activeSnapshot.versionName}</strong> (
                    {activeSnapshot.engineVersion
                      ? `Engine v${activeSnapshot.engineVersion}`
                      : "Engine unknown"}
                    {activeSnapshot.formulaVersion ?? activeSnapshot.response.formula_version
                      ? ` · Formula ${
                          activeSnapshot.formulaVersion ?? activeSnapshot.response.formula_version
                        }`
                      : ""}
                    ).
                    {health?.version &&
                    activeSnapshot.engineVersion &&
                    activeSnapshot.engineVersion !== health.version
                      ? ` Live engine is now v${health.version} — scoring differences may reflect engine calibration.`
                      : ""}
                  </span>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      setCompareSubTab("history");
                      setActiveView("compare_history");
                    }}
                    className="rounded border border-sky-400/40 bg-[#0b1019] px-2.5 py-1 font-medium text-sky-200 hover:border-sky-300"
                  >
                    All Snapshots
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      runAnalysis({
                        decklist_text:
                          activeSnapshot.decklistText ||
                          reconstructDecklistText(activeSnapshot.response),
                        deck_name: activeSnapshot.deckName,
                        commander_overrides: activeSnapshot.response.commanders.map(
                          (c) => c.name ?? c.input_name,
                        ),
                      })
                    }
                    className="inline-flex items-center gap-1 rounded bg-sky-500 px-2.5 py-1 font-semibold text-slate-950 hover:bg-sky-400"
                  >
                    <RefreshCw className="h-3 w-3" />
                    Re-analyze Live
                  </button>
                </div>
              </div>
            )}

            <ScoreHeroBanner
              data={analysisData}
              engineVersion={analysisData.engine_version ?? health?.version ?? null}
              onInspectPillar={handleInspectPillar}
              onInspectCard={handleInspectCard}
              onJumpToGameChangers={handleJumpToGameChangers}
              onSaveSnapshot={handleSaveCurrentSnapshot}
              suggestedVersionName={suggestedVersionName}
              snapshotNotice={snapshotNotice}
            />

            {/* 5-Tab Workspace Navigation */}
            <nav
              role="tablist"
              aria-label="Deck analysis views"
              className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-800/90 bg-[#0f1520] p-1.5 print:hidden"
            >
              <button
                type="button"
                role="tab"
                aria-selected={activeView === "summary"}
                onClick={() => setActiveView("summary")}
                className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-medium transition ${
                  activeView === "summary"
                    ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <LayoutDashboard className="h-3.5 w-3.5" />
                Summary
              </button>

              <button
                type="button"
                role="tab"
                aria-selected={activeView === "decklist"}
                onClick={() => setActiveView("decklist")}
                className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-medium transition ${
                  activeView === "decklist"
                    ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <List className="h-3.5 w-3.5" />
                Decklist
                <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                  {totalCardCount}
                </span>
              </button>

              <button
                type="button"
                role="tab"
                aria-selected={activeView === "mana"}
                onClick={() => setActiveView("mana")}
                className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-medium transition ${
                  activeView === "mana"
                    ? "bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/35"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <Gauge className="h-3.5 w-3.5" />
                Mana &amp; Goldfish
                <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                  {analysisData.simulation
                    ? `${analysisData.simulation.iterations.toLocaleString()} hands`
                    : "Static"}
                </span>
              </button>

              <button
                type="button"
                role="tab"
                aria-selected={activeView === "synergy"}
                onClick={() => setActiveView("synergy")}
                className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-medium transition ${
                  activeView === "synergy"
                    ? "bg-sky-500/15 text-sky-300 ring-1 ring-sky-500/35"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <Network className="h-3.5 w-3.5" />
                Combos &amp; Synergy
                <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                  {synergyTabBadge}
                </span>
              </button>

              <button
                type="button"
                role="tab"
                aria-selected={activeView === "compare_history"}
                onClick={() => setActiveView("compare_history")}
                className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-medium transition ${
                  activeView === "compare_history"
                    ? "bg-sky-500/15 text-sky-300 ring-1 ring-sky-500/35"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <GitCompare className="h-3.5 w-3.5" />
                Compare &amp; History
                <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                  {snapshots.length}
                </span>
              </button>

              {lastRunMeta && (
                <div className="ml-auto flex flex-wrap items-center gap-2 px-2 py-1 font-mono text-[11px] text-slate-400">
                  <span
                    className={`rounded border px-2 py-0.5 ${
                      lastRunMeta.fromCache
                        ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                        : "border-slate-700 bg-[#0b1019] text-slate-300"
                    }`}
                  >
                    {lastRunMeta.fromCache
                      ? `Cached · ${lastRunMeta.elapsedMs} ms`
                      : `Analyzed in ${lastRunMeta.elapsedMs} ms`}
                  </span>
                  <button
                    type="button"
                    onClick={() =>
                      runAnalysis(lastRunMeta.req, lastRunMeta.sampleId, { forceRefresh: true })
                    }
                    className="inline-flex items-center gap-1 rounded border border-slate-700 bg-[#0b1019] px-2 py-0.5 text-[10px] text-slate-200 transition hover:border-amber-400/50 hover:text-amber-200"
                  >
                    <RefreshCw className="h-2.5 w-2.5" />
                    Re-run fresh
                  </button>
                </div>
              )}
            </nav>

            {activeView === "summary" ? (
              <ViewErrorBoundary viewName="Deck Summary">
                <div className="space-y-6">
                  <div className="grid gap-6 lg:grid-cols-2">
                    <Suspense
                      fallback={
                        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                          Loading deck breakdown radar...
                        </div>
                      }
                    >
                      <DeckBreakdownRadarCard
                        pillars={analysisData.analysis.pillars}
                        onSelectPillar={(key) => handleInspectPillar(key)}
                      />
                    </Suspense>

                    <Suspense
                      fallback={
                        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                          Loading strengths and watch-outs...
                        </div>
                      }
                    >
                      <StrengthsWatchoutsCard
                        data={analysisData}
                        onInspectPillar={(key) => handleInspectPillar(key)}
                        onInspectCard={handleInspectCard}
                      />
                    </Suspense>
                  </div>

                  <CommanderLensCard
                    lenses={analysisData.analysis.active_lenses}
                    rawAvgCmc={analysisData.analysis.raw_avg_cmc}
                    effectiveAvgCmc={analysisData.analysis.effective_avg_cmc}
                    commanderThemes={commanderThemes}
                    onOpenSynergyExplorer={() => handleExploreSynergyCard()}
                    onOpenDetectedThemes={
                      analysisData.intelligence ? handleOpenDetectedThemes : undefined
                    }
                  />

                  <Suspense
                    fallback={
                      <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                        Loading analysis coverage...
                      </div>
                    }
                  >
                    <AnalysisCoverageAccordion
                      data={analysisData}
                      engineVersion={analysisData.engine_version ?? health?.version ?? null}
                    />
                  </Suspense>
                </div>
              </ViewErrorBoundary>
            ) : activeView === "decklist" ? (
              <ViewErrorBoundary viewName="Decklist">
                <Suspense
                  fallback={
                    <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                      Loading decklist explorer...
                    </div>
                  }
                >
                  <DecklistExplorer
                    commanders={analysisData.commanders}
                    mainboard={analysisData.mainboard}
                    cardBreakdowns={analysisData.analysis.card_breakdowns}
                    comboCardNames={comboCardNames}
                    gameChangerNames={analysisData.analysis.official_bracket.game_changers.map(
                      (gc) => gc.name,
                    )}
                    skippedCardNames={analysisData.intelligence?.skipped ?? []}
                    initialFilterOverride={decklistFilterOverride}
                    onInspectCard={handleInspectCard}
                  />
                </Suspense>
              </ViewErrorBoundary>
            ) : activeView === "mana" ? (
              <ViewErrorBoundary viewName="Mana & Goldfish">
                <div className="space-y-6">
                  <Suspense
                    fallback={
                      <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                        Loading mana curve and color fixing...
                      </div>
                    }
                  >
                    <ManaCurveAndFixingSection
                      manaCurve={analysisData.analysis.mana_curve}
                      colorFixing={analysisData.analysis.color_fixing}
                      untappedLandRatio={analysisData.analysis.untapped_land_ratio}
                      totalLands={analysisData.analysis.total_lands}
                      rampCount={modeledInputs?.rampCount ?? 0}
                      fastManaCount={modeledInputs?.fastManaCount ?? 0}
                      drawCount={modeledInputs?.drawCount ?? 0}
                      rawAvgCmc={modeledInputs?.rawAvgCmc ?? analysisData.analysis.raw_avg_cmc}
                      effectiveAvgCmc={
                        modeledInputs?.effectiveAvgCmc ?? analysisData.analysis.effective_avg_cmc
                      }
                      onSelectPillar={(key) => handleInspectPillar(key)}
                    />
                  </Suspense>

                  <Suspense
                    fallback={
                      <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                        Loading Goldfish simulator...
                      </div>
                    }
                  >
                    <SimulationExplorer
                      data={analysisData}
                      onInspectCard={handleInspectCard}
                      onInspectPillar={handleInspectPillar}
                    />
                  </Suspense>
                </div>
              </ViewErrorBoundary>
            ) : activeView === "synergy" ? (
              <ViewErrorBoundary viewName="Combos & Synergy">
                <div className="space-y-4">
                  <div
                    role="tablist"
                    aria-label="Combos and synergy views"
                    className="inline-flex flex-wrap gap-1.5 rounded-lg border border-slate-800 bg-[#0b1019] p-1 print:hidden"
                  >
                    <button
                      type="button"
                      role="tab"
                      aria-selected={synergySubTab === "combos"}
                      onClick={() => setSynergySubTab("combos")}
                      className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
                        synergySubTab === "combos"
                          ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35"
                          : "text-slate-400 hover:text-slate-200"
                      }`}
                    >
                      Combos, Cuts &amp; Ideas
                    </button>
                    <button
                      type="button"
                      role="tab"
                      aria-selected={synergySubTab === "explorer"}
                      onClick={() => setSynergySubTab("explorer")}
                      className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
                        synergySubTab === "explorer"
                          ? "bg-sky-500/15 text-sky-300 ring-1 ring-sky-500/35"
                          : "text-slate-400 hover:text-slate-200"
                      }`}
                    >
                      Synergy Explorer
                    </button>
                    <button
                      type="button"
                      role="tab"
                      aria-selected={synergySubTab === "themes"}
                      onClick={() => setSynergySubTab("themes")}
                      className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
                        synergySubTab === "themes"
                          ? "bg-sky-500/15 text-sky-300 ring-1 ring-sky-500/35"
                          : "text-slate-400 hover:text-slate-200"
                      }`}
                    >
                      Detected Themes
                    </button>
                  </div>

                  {synergySubTab === "combos" ? (
                    <InspectorTabs
                      combos={analysisData.combos}
                      comboWarning={analysisData.combo_warning}
                      allCards={allDeckCards}
                      lensEvaluation={analysisData.lens_evaluation}
                      antiSynergies={analysisData.analysis.anti_synergies}
                      topSynergyCards={analysisData.analysis.top_synergy_cards}
                      improvements={analysisData.analysis.improvements}
                      officialBracket={analysisData.analysis.official_bracket}
                      onInspectCard={handleInspectCard}
                    />
                  ) : synergySubTab === "explorer" ? (
                    <Suspense
                      fallback={
                        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                          Loading interactive synergy explorer...
                        </div>
                      }
                    >
                      <SynergyExplorer
                        data={analysisData}
                        initialFocusCard={synergyFocusCard}
                        isHistoricalSnapshot={Boolean(activeSnapshot)}
                        onInspectCard={handleInspectCard}
                      />
                    </Suspense>
                  ) : analysisData.intelligence ? (
                    <Suspense
                      fallback={
                        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                          Loading detected deck themes...
                        </div>
                      }
                    >
                      <StrategyIntelligenceCard
                        intelligence={analysisData.intelligence}
                        onInspectCard={handleInspectCard}
                        onOpenSynergyExplorer={handleExploreSynergyCard}
                      />
                    </Suspense>
                  ) : (
                    <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                      No card interaction themes were detected for this deck snapshot.
                    </div>
                  )}
                </div>
              </ViewErrorBoundary>
            ) : activeView === "wipe_logger" ? (
              <ViewErrorBoundary viewName="Boardwipe Logger">
                <Suspense
                  fallback={
                    <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                      Loading boardwipe game logger...
                    </div>
                  }
                >
                  <BoardwipeLoggerView
                    entries={wipeLogs}
                    activeDeck={analysisData}
                    onAddOrUpdate={handleSaveWipeLog}
                    onDelete={handleDeleteWipeLog}
                    onImportEntries={handleImportWipeLogs}
                    onClearAll={handleClearWipeLogs}
                    onBackToDeck={() => setActiveView("summary")}
                  />
                </Suspense>
              </ViewErrorBoundary>
            ) : (
              <ViewErrorBoundary viewName="Compare & History">
                <div className="space-y-4">
                  <div
                    role="tablist"
                    aria-label="Compare and history views"
                    className="inline-flex flex-wrap gap-1.5 rounded-lg border border-slate-800 bg-[#0b1019] p-1 print:hidden"
                  >
                    <button
                      type="button"
                      role="tab"
                      aria-selected={compareSubTab === "history"}
                      onClick={() => setCompareSubTab("history")}
                      className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                        compareSubTab === "history"
                          ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35"
                          : "text-slate-400 hover:text-slate-200"
                      }`}
                    >
                      Saved History ({snapshots.length})
                    </button>
                    <button
                      type="button"
                      role="tab"
                      aria-selected={compareSubTab === "compare"}
                      onClick={() => setCompareSubTab("compare")}
                      className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                        compareSubTab === "compare"
                          ? "bg-sky-500/15 text-sky-300 ring-1 ring-sky-500/35"
                          : "text-slate-400 hover:text-slate-200"
                      }`}
                    >
                      Compare Decks
                    </button>
                  </div>

                  {compareSubTab === "history" ? (
                    <Suspense
                      fallback={
                        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                          Loading deck history...
                        </div>
                      }
                    >
                      <DeckHistoryView
                        snapshots={snapshots}
                        currentEngineVersion={analysisData.engine_version ?? health?.version ?? null}
                        currentFormulaVersion={analysisData.formula_version ?? null}
                        activeSnapshotId={activeSnapshotId}
                        storageError={storageError}
                        onLoadSnapshot={handleLoadSnapshot}
                        onRestoreToEditor={handleRestoreToEditor}
                        onUpdateSnapshot={handleUpdateSnapshot}
                        onDeleteSnapshot={handleDeleteSnapshot}
                        onClearAll={handleClearAllSnapshots}
                        onImportJson={handleImportSnapshotsJson}
                        onCompareSnapshots={handleCompareSnapshots}
                        onCompareVsActive={handleCompareVsActive}
                      />
                    </Suspense>
                  ) : (
                    <Suspense
                      fallback={
                        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                          Loading deck comparison...
                        </div>
                      }
                    >
                      <DeckComparisonView
                        activeDeck={analysisData}
                        activeDeckLabel={deriveDefaultDeckName(analysisData)}
                        currentEngineVersion={analysisData.engine_version ?? health?.version ?? null}
                        snapshots={snapshots}
                        samples={samples}
                        initialSideA={comparisonSeed?.sideA}
                        initialSideB={comparisonSeed?.sideB}
                        onInspectCardFromDeck={handleInspectCardFromDeck}
                      />
                    </Suspense>
                  )}
                </div>
              </ViewErrorBoundary>
            )}
          </div>
        )}

        {!isAnalyzing &&
          !analysisData &&
          activeView !== "compare_history" &&
          activeView !== "wipe_logger" && (
          <section className="grid gap-4 md:grid-cols-3">
            <div className="rounded-xl border border-slate-800/80 bg-[#0f1520]/70 p-5">
              <p className="font-mono text-xs text-amber-400">01 / POWER &amp; BRACKET</p>
              <h3 className="mt-1.5 text-sm font-semibold text-white">How strong is my deck?</h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-400">
                Scores your deck from 0.0 to 10.0 across 6 areas and checks Official Commander
                Brackets (1–5) alongside real table power.
              </p>
            </div>
            <div className="rounded-xl border border-slate-800/80 bg-[#0f1520]/70 p-5">
              <p className="font-mono text-xs text-sky-400">02 / STRATEGY &amp; CURVE</p>
              <h3 className="mt-1.5 text-sm font-semibold text-white">
                How well is my deck built?
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-400">
                Adjusts for your commander&apos;s gameplan—like Polymorph or cheat-into-play
                decks—so big payoffs are judged by Effective eCMC instead of printed cost.
              </p>
            </div>
            <div className="rounded-xl border border-slate-800/80 bg-[#0f1520]/70 p-5">
              <p className="font-mono text-xs text-emerald-400">03 / MANA &amp; UPGRADES</p>
              <h3 className="mt-1.5 text-sm font-semibold text-white">How can my deck improve?</h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-400">
                Highlights weak fits to cut, color-fixing gaps, missing interaction, and combos—plus
                1,000 solo Goldfish test hands.
              </p>
            </div>
          </section>
        )}
      </main>

      {analysisData && drawerOpen && (
        <Suspense fallback={null}>
          <TransparentMathDrawer
            open={drawerOpen}
            pillars={analysisData.analysis.pillars}
            powerRating={analysisData.analysis.power_rating}
            selectedPillarKey={selectedPillarKey}
            cardBreakdowns={analysisData.analysis.card_breakdowns}
            onSelectPillar={setSelectedPillarKey}
            onInspectCard={handleInspectCard}
            onClose={() => setDrawerOpen(false)}
          />
        </Suspense>
      )}

      {inspectedCardContext && (
        <Suspense fallback={null}>
          <CardInspectorDrawer
            open={Boolean(inspectedCardContext)}
            data={inspectedCardContext.data}
            cardName={inspectedCardContext.cardName}
            onSelectCard={(name) => handleInspectCardFromDeck(name, inspectedCardContext.data)}
            onOpenSynergyExplorer={
              analysisData && inspectedCardContext.data === analysisData
                ? handleExploreSynergyCard
                : undefined
            }
            onClose={() => setInspectedCardContext(null)}
          />
        </Suspense>
      )}
    </div>
  );
}
