import { Activity, Database, Gauge, Layers, LayoutDashboard, Loader2, Network } from "lucide-react";
import { Suspense, lazy, useEffect, useState } from "react";

import { CommanderLensCard } from "./components/CommanderLensCard";
import { ImportPanel } from "./components/ImportPanel";
import { InspectorTabs } from "./components/InspectorTabs";
import { ScoreHeroBanner } from "./components/ScoreHeroBanner";
import { ApiRequestError, analyzeDeck, fetchHealth, fetchSamples } from "./lib/api";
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

type WorkspaceTab = "overview" | "synergy" | "simulation";

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);

  const [samples, setSamples] = useState<SampleDeckSummary[]>([]);
  const [samplesLoading, setSamplesLoading] = useState(true);

  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [activeSampleId, setActiveSampleId] = useState<string | null>(null);
  const [analysisData, setAnalysisData] = useState<DeckAnalyzeResponse | null>(null);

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
  const [inspectedCardName, setInspectedCardName] = useState<string | null>(null);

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

  async function runAnalysis(req: DeckAnalyzeRequest, sampleId: string | null = null) {
    setIsAnalyzing(true);
    setActiveSampleId(sampleId);
    setErrorBanner(null);
    setInspectedCardName(null);
    setSynergyFocusCard(null);
    setActiveView("overview");

    try {
      const result = await analyzeDeck(req);
      setAnalysisData(result);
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

  function handleInspectPillar(key?: PillarKey) {
    if (key) {
      setSelectedPillarKey(key);
    } else if (analysisData?.analysis.pillars.length) {
      setSelectedPillarKey(analysisData.analysis.pillars[0].key);
    }
    setInspectedCardName(null);
    setDrawerOpen(true);
  }

  function handleInspectCard(cardName: string) {
    setDrawerOpen(false);
    setInspectedCardName(cardName);
  }

  function handleExploreSynergyCard(cardName?: string) {
    setDrawerOpen(false);
    setInspectedCardName(null);
    setSynergyFocusCard(cardName ?? null);
    setActiveView("synergy");
  }

  return (
    <div className="min-h-screen bg-[#080c12] text-slate-100">
      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#080c12]/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-amber-500/35 bg-amber-500/10 text-amber-300">
              <Layers className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-semibold tracking-tight text-white sm:text-lg">
                MTGRanking
              </h1>
              <p className="text-[11px] text-slate-400">
                Context-Aware Commander (EDH) Analyzer
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 rounded-full border border-slate-800 bg-[#0f1520] px-3 py-1.5 text-xs">
            <Activity className="h-3.5 w-3.5 text-amber-400" />
            {health ? (
              <span className="flex items-center gap-2 text-slate-200">
                <span className="h-2 w-2 rounded-full bg-emerald-400" />
                <span className="hidden sm:inline">Engine</span> v{health.version}
                <span className="text-slate-600">|</span>
                <Database className="h-3.5 w-3.5 text-slate-400" />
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
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 sm:py-8">
        <ImportPanel
          samples={samples}
          samplesLoading={samplesLoading}
          isAnalyzing={isAnalyzing}
          activeSampleId={activeSampleId}
          errorBanner={errorBanner}
          onClearError={() => setErrorBanner(null)}
          forcePasteTrigger={forcePasteTrigger}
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

        {isAnalyzing && (
          <div className="flex items-center justify-center gap-3 rounded-xl border border-slate-800 bg-[#0f1520] p-10 text-sm text-slate-300">
            <Loader2 className="h-5 w-5 animate-spin text-amber-400" />
            <span>
              Resolving Scryfall cards, evaluating Commander Lenses, checking combos &amp;
              hypergeometric fixing...
            </span>
          </div>
        )}

        {!isAnalyzing && analysisData && (
          <div className="space-y-6">
            <ScoreHeroBanner
              data={analysisData}
              onInspectPillar={handleInspectPillar}
              onInspectCard={handleInspectCard}
            />

            {/* Workspace Tab Switcher */}
            <nav
              role="tablist"
              aria-label="Deck analysis views"
              className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-800/90 bg-[#0f1520] p-1.5"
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
            </nav>

            {activeView === "synergy" ? (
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
                  onInspectCard={handleInspectCard}
                />
              </Suspense>
            ) : activeView === "simulation" ? (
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
            ) : (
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
                    engineVersion={health?.version ?? null}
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
                  allCards={[...analysisData.commanders, ...analysisData.mainboard]}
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
                    comboCardNames={Array.from(
                      new Set(
                        [
                          ...analysisData.combos.two_card_combos,
                          ...analysisData.combos.three_card_combos,
                          ...analysisData.combos.four_plus_card_combos,
                        ].flatMap((entry) =>
                          entry.pieces.filter((p) => p.is_in_deck).map((p) => p.name),
                        ),
                      ),
                    )}
                    onInspectCard={handleInspectCard}
                  />
                </Suspense>
              </>
            )}
          </div>
        )}

        {!isAnalyzing && !analysisData && (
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

      {analysisData && inspectedCardName && (
        <Suspense fallback={null}>
          <CardInspectorDrawer
            open={Boolean(inspectedCardName)}
            data={analysisData}
            cardName={inspectedCardName}
            onSelectCard={handleInspectCard}
            onOpenSynergyExplorer={handleExploreSynergyCard}
            onClose={() => setInspectedCardName(null)}
          />
        </Suspense>
      )}
    </div>
  );
}
