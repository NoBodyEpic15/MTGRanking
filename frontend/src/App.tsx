import {
  Activity,
  Database,
  Gauge,
  GitCompare,
  History,
  Layers,
  LayoutDashboard,
  Loader2,
  Network,
  RefreshCw,
} from "lucide-react";
import { Suspense, lazy, useEffect, useMemo, useState } from "react";

import { CommanderLensCard } from "./components/CommanderLensCard";
import { ImportPanel, type RestoredDeckDraft } from "./components/ImportPanel";
import { InspectorTabs } from "./components/InspectorTabs";
import { ScoreHeroBanner } from "./components/ScoreHeroBanner";
import { ViewErrorBoundary } from "./components/ViewErrorBoundary";
import { ApiRequestError, analyzeDeckCached, fetchHealth, fetchSamples } from "./lib/api";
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
import type {
  DeckAnalyzeRequest,
  DeckAnalyzeResponse,
  HealthResponse,
  PillarKey,
  SampleDeckSummary,
} from "./types/api";

const AnalysisExplainabilityPanel = lazy(() =>
  import("./components/AnalysisExplainabilityPanel").then((m) => ({
    default: m.AnalysisExplainabilityPanel,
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
const ChartsSection = lazy(() =>
  import("./components/ChartsSection").then((m) => ({ default: m.ChartsSection })),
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

type WorkspaceTab = "overview" | "synergy" | "simulation" | "history" | "compare";

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);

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

  const [activeView, setActiveView] = useState<WorkspaceTab>("overview");
  const [synergyFocusCard, setSynergyFocusCard] = useState<string | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [selectedPillarKey, setSelectedPillarKey] = useState<PillarKey>("effective_speed");
  const [inspectedCardContext, setInspectedCardContext] = useState<{
    cardName: string;
    data: DeckAnalyzeResponse;
  } | null>(null);

  useEffect(() => {
    fetchHealth()
      .then((data) => {
        setHealth(data);
        setHealthError(null);
      })
      .catch((err: Error) => {
        setHealthError(err.message);
      });

    fetchSamples()
      .then((res) => {
        setSamples(res.samples);
      })
      .catch(() => {
        // Non-fatal if API is temporarily down; user can retry on action.
      })
      .finally(() => {
        setSamplesLoading(false);
      });
  }, []);

  async function runAnalysis(
    req: DeckAnalyzeRequest,
    sampleId: string | null = null,
    options?: { forceRefresh?: boolean },
  ) {
    setIsAnalyzing(true);
    setActiveSampleId(sampleId);
    setActiveSnapshotId(null);
    setSnapshotNotice(null);
    setErrorBanner(null);
    setInspectedCardContext(null);
    setSynergyFocusCard(null);
    setActiveView("overview");
    setLastSubmittedDecklistText(req.decklist_text?.trim() ? req.decklist_text : null);

    try {
      const { data, fromCache, elapsedMs } = await analyzeDeckCached(req, options);
      setAnalysisData(data);
      setLastRunMeta({ req, sampleId, fromCache, elapsedMs });
    } catch (err) {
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
    setSnapshotNotice(null);
    setLastRunMeta(null);
    setActiveSampleId(snapshot.response.sample_deck_id ?? null);
    setActiveSnapshotId(snapshot.id);
    setLastSubmittedDecklistText(snapshot.decklistText);
    setAnalysisData(snapshot.response);
    setActiveView("overview");
  }

  function handleRestoreToEditor(snapshot: DeckSnapshot) {
    setRestoredDraft({
      nonce: Date.now(),
      decklistText: snapshot.decklistText || reconstructDecklistText(snapshot.response),
      deckName: snapshot.deckName,
      commanders: snapshot.response.commanders.map((c) => c.name ?? c.input_name),
    });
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
    setActiveView("compare");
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
    setActiveView("compare");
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
    setActiveView("synergy");
  }

  const activeSnapshot = activeSnapshotId
    ? snapshots.find((s) => s.id === activeSnapshotId) ?? null
    : null;

  const allDeckCards = useMemo(
    () => (analysisData ? [...analysisData.commanders, ...analysisData.mainboard] : []),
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
                Context-Aware Commander (EDH) Analyzer
              </p>
            </div>
          </div>

          <div className="flex max-w-full flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() =>
                setActiveView((prev) =>
                  prev === "compare" && analysisData ? "overview" : "compare",
                )
              }
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                activeView === "compare"
                  ? "border-sky-500/50 bg-sky-500/15 text-sky-200"
                  : "border-slate-800 bg-[#0f1520] text-slate-300 hover:border-slate-700 hover:text-white"
              }`}
            >
              <GitCompare className="h-3.5 w-3.5 text-sky-400" />
              <span>Compare</span>
            </button>

            <button
              type="button"
              onClick={() =>
                setActiveView((prev) =>
                  prev === "history" && analysisData ? "overview" : "history",
                )
              }
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                activeView === "history"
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

            <div className="flex max-w-full flex-wrap items-center gap-2 rounded-full border border-slate-800 bg-[#0f1520] px-2.5 py-1.5 text-xs sm:px-3">
              <Activity className="h-3.5 w-3.5 shrink-0 text-amber-400" />
              {health ? (
                <span className="flex flex-wrap items-center gap-1.5 text-slate-200 sm:gap-2">
                  <span className="h-2 w-2 shrink-0 rounded-full bg-emerald-400" />
                  <span className="hidden sm:inline">Engine</span> v{health.version}
                  <span className="text-slate-600">|</span>
                  <Database className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                  <span className="font-mono text-[11px] text-emerald-300">{health.database}</span>
                </span>
              ) : healthError ? (
                <span className="flex items-center gap-2 text-amber-300">
                  <span className="h-2 w-2 rounded-full bg-amber-400" />
                  Engine offline
                </span>
              ) : (
                <span className="text-slate-400">Connecting...</span>
              )}
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-3 py-5 sm:px-6 sm:py-8">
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

        {isAnalyzing && (
          <div className="flex items-center justify-center gap-3 rounded-xl border border-slate-800 bg-[#0f1520] p-10 text-sm text-slate-300">
            <Loader2 className="h-5 w-5 animate-spin text-amber-400" />
            <span>
              Resolving Scryfall cards, evaluating Commander Lenses, checking combos &amp;
              hypergeometric fixing...
            </span>
          </div>
        )}

        {!isAnalyzing && !analysisData && activeView === "history" && (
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

        {!isAnalyzing && !analysisData && activeView === "compare" && (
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
                    onClick={() => setActiveView("history")}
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
              onSaveSnapshot={handleSaveCurrentSnapshot}
              suggestedVersionName={suggestedVersionName}
              snapshotNotice={snapshotNotice}
            />

            {/* Workspace Tab Switcher */}
            <nav
              role="tablist"
              aria-label="Deck analysis views"
              className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-800/90 bg-[#0f1520] p-1.5 print:hidden"
            >
              <button
                type="button"
                role="tab"
                aria-selected={activeView === "overview"}
                onClick={() => setActiveView("overview")}
                className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-medium transition ${
                  activeView === "overview"
                    ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <LayoutDashboard className="h-3.5 w-3.5" />
                Overview &amp; Pillars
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
                Synergy Explorer
                <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                  {analysisData.intelligence
                    ? analysisData.intelligence.total_links >
                      analysisData.intelligence.links.length
                      ? `${analysisData.intelligence.links.length}/${analysisData.intelligence.total_links}`
                      : analysisData.intelligence.links.length
                    : "N/A"}
                </span>
              </button>

              <button
                type="button"
                role="tab"
                aria-selected={activeView === "simulation"}
                onClick={() => setActiveView("simulation")}
                className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-medium transition ${
                  activeView === "simulation"
                    ? "bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/35"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <Gauge className="h-3.5 w-3.5" />
                Simulation Explorer
                <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                  {analysisData.simulation
                    ? `${analysisData.simulation.iterations.toLocaleString()} runs`
                    : "Static"}
                </span>
              </button>

              <button
                type="button"
                role="tab"
                aria-selected={activeView === "history"}
                onClick={() => setActiveView("history")}
                className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-medium transition ${
                  activeView === "history"
                    ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <History className="h-3.5 w-3.5" />
                History
                <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                  {snapshots.length}
                </span>
              </button>

              <button
                type="button"
                role="tab"
                aria-selected={activeView === "compare"}
                onClick={() => setActiveView("compare")}
                className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-medium transition ${
                  activeView === "compare"
                    ? "bg-sky-500/15 text-sky-300 ring-1 ring-sky-500/35"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <GitCompare className="h-3.5 w-3.5" />
                Compare Decks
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

            {activeView === "synergy" ? (
              <ViewErrorBoundary viewName="Synergy Explorer">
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
              </ViewErrorBoundary>
            ) : activeView === "simulation" ? (
              <ViewErrorBoundary viewName="Simulation Explorer">
                <Suspense
                  fallback={
                    <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                      Loading simulation explorer...
                    </div>
                  }
                >
                  <SimulationExplorer
                    data={analysisData}
                    onInspectCard={handleInspectCard}
                    onInspectPillar={handleInspectPillar}
                  />
                </Suspense>
              </ViewErrorBoundary>
            ) : activeView === "history" ? (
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
              </ViewErrorBoundary>
            ) : activeView === "compare" ? (
              <ViewErrorBoundary viewName="Deck Comparison">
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
              </ViewErrorBoundary>
            ) : (
              <ViewErrorBoundary viewName="Deck Overview">
              <>
                <Suspense
                  fallback={
                    <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                      Loading diagnosis and coverage summary...
                    </div>
                  }
                >
                  <AnalysisExplainabilityPanel
                    data={analysisData}
                    engineVersion={analysisData.engine_version ?? health?.version ?? null}
                    onInspectPillar={(key) => handleInspectPillar(key)}
                    onInspectCard={handleInspectCard}
                  />
                </Suspense>

                <CommanderLensCard
                  lenses={analysisData.analysis.active_lenses}
                  rawAvgCmc={analysisData.analysis.raw_avg_cmc}
                  effectiveAvgCmc={analysisData.analysis.effective_avg_cmc}
                />

                {analysisData.intelligence && (
                  <Suspense
                    fallback={
                      <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                        Loading strategy intelligence...
                      </div>
                    }
                  >
                    <StrategyIntelligenceCard
                      intelligence={analysisData.intelligence}
                      onInspectCard={handleInspectCard}
                      onOpenSynergyExplorer={handleExploreSynergyCard}
                    />
                  </Suspense>
                )}

                <Suspense
                  fallback={
                    <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-6 text-xs text-slate-400">
                      Loading interactive charts...
                    </div>
                  }
                >
                  <ChartsSection
                    pillars={analysisData.analysis.pillars}
                    manaCurve={analysisData.analysis.mana_curve}
                    colorFixing={analysisData.analysis.color_fixing}
                    untappedLandRatio={analysisData.analysis.untapped_land_ratio}
                    totalLands={analysisData.analysis.total_lands}
                    simulation={analysisData.simulation}
                    simulationWarning={analysisData.simulation_warning}
                    onSelectPillar={(key) => handleInspectPillar(key)}
                    onOpenSimulationExplorer={() => setActiveView("simulation")}
                  />
                </Suspense>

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
                    onInspectCard={handleInspectCard}
                  />
                </Suspense>
              </>
              </ViewErrorBoundary>
            )}
          </div>
        )}

        {!isAnalyzing &&
          !analysisData &&
          activeView !== "history" &&
          activeView !== "compare" && (
          <section className="grid gap-4 md:grid-cols-3">
            <div className="rounded-xl border border-slate-800/80 bg-[#0f1520]/70 p-5">
              <p className="font-mono text-xs text-amber-400">01 / TABLE POWER</p>
              <h3 className="mt-1.5 text-sm font-semibold text-white">
                How strong is my deck?
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-400">
                Scores 0.0–10.0 across card quality, synergy, combo lethality, velocity, and
                disruption against December 2026 WotC Commander Brackets (1–5).
              </p>
            </div>
            <div className="rounded-xl border border-slate-800/80 bg-[#0f1520]/70 p-5">
              <p className="font-mono text-xs text-sky-400">02 / DECKBUILDING</p>
              <h3 className="mt-1.5 text-sm font-semibold text-white">
                How well is my deck built?
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-400">
                Applies Commander Lenses like POLYMORPH_CHEAT_LENS so high-CMC payoffs score by
                Effective eCMC instead of false mana-curve penalties.
              </p>
            </div>
            <div className="rounded-xl border border-slate-800/80 bg-[#0f1520]/70 p-5">
              <p className="font-mono text-xs text-emerald-400">03 / IMPROVEMENTS</p>
              <h3 className="mt-1.5 text-sm font-semibold text-white">
                How can my deck improve?
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-400">
                Surfaces concrete anti-synergy cuts, hypergeometric color pip shortages, missing
                interaction, and bracket-compliance swaps.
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
