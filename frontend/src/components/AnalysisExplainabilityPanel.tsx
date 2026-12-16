import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Database,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { useEffect, useState } from "react";

import { formatArchetypeLabel, splitStrategies } from "../lib/intelligence";
import type { DeckAnalyzeResponse, PillarKey } from "../types/api";
import { METRIC_EXPLANATIONS, MetricExplainer } from "./MetricExplainer";

interface AnalysisExplainabilityPanelProps {
  data: DeckAnalyzeResponse;
  engineVersion?: string | null;
  onInspectPillar?: (key: PillarKey) => void;
  onInspectCard?: (cardName: string) => void;
}

export function StrengthsWatchoutsCard({
  data,
  onInspectPillar,
  onInspectCard,
}: Omit<AnalysisExplainabilityPanelProps, "engineVersion">) {
  const { analysis, combos, simulation, intelligence } = data;

  const strongPillars = analysis.pillars.filter((p) => p.score >= 7.0);
  const weakPillars = analysis.pillars.filter((p) => p.score <= 5.5);

  const healthyColors = analysis.color_fixing.filter((c) => c.status === "healthy");
  const strainedColors = analysis.color_fixing.filter((c) => c.status !== "healthy");

  const highPriorityImprovements = analysis.improvements.filter(
    (imp) => imp.priority === "high",
  );

  const cmcReduction = analysis.raw_avg_cmc - analysis.effective_avg_cmc;
  const commanderThemes = intelligence ? splitStrategies(intelligence).commanderThemes : [];
  const topCommanderTheme = commanderThemes[0] ?? null;

  const hasSimulationWarningRates =
    simulation !== null &&
    (simulation.mana_screw_rate >= 0.15 || simulation.mana_flood_rate >= 0.15);

  const hasAnyStrength =
    strongPillars.length > 0 ||
    (analysis.color_fixing.length > 0 && strainedColors.length === 0) ||
    combos.total_exact_combos > 0 ||
    cmcReduction >= 0.25 ||
    topCommanderTheme !== null;

  const hasAnyVulnerability =
    weakPillars.length > 0 ||
    strainedColors.length > 0 ||
    analysis.anti_synergies.length > 0 ||
    highPriorityImprovements.length > 0 ||
    hasSimulationWarningRates;

  return (
    <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
      <div className="flex items-start justify-between gap-2 border-b border-slate-800/80 pb-3">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-emerald-400">
            Deck Summary
          </p>
          <h3 className="mt-0.5 text-base font-semibold text-white">
            Strengths &amp; Watch-Outs
          </h3>
        </div>
        <Sparkles className="h-4 w-4 shrink-0 text-emerald-400" />
      </div>

      <div className="mt-4 space-y-4 text-xs">
        <div>
          <p className="mb-2 flex items-center gap-1.5 font-mono text-[11px] uppercase tracking-wider text-emerald-300">
            <CheckCircle2 className="h-3.5 w-3.5" />
            Strengths
          </p>
          {!hasAnyStrength ? (
            <p className="rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2 text-slate-400">
              No category scored 7.0+, and no verified combos or mana-curve discounts fired.
            </p>
          ) : (
            <ul className="space-y-2">
              {strongPillars.length > 0 && (
                <li className="rounded-lg border border-emerald-500/20 bg-[#0b1019] px-3 py-2">
                  <span className="text-slate-300">Strongest areas (7.0+): </span>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {strongPillars.map((p) => (
                      <button
                        key={p.key}
                        type="button"
                        onClick={() => onInspectPillar?.(p.key)}
                        className="rounded border border-emerald-500/35 bg-emerald-500/10 px-2 py-0.5 font-mono text-[11px] text-emerald-300 hover:border-emerald-400"
                      >
                        {p.label}: {p.score.toFixed(1)}
                      </button>
                    ))}
                  </div>
                </li>
              )}

              {analysis.color_fixing.length > 0 && strainedColors.length === 0 && (
                <li className="rounded-lg border border-emerald-500/20 bg-[#0b1019] px-3 py-2 text-slate-200">
                  Color fixing looks <strong>healthy</strong> across all{" "}
                  {healthyColors.length} color
                  {healthyColors.length === 1 ? "" : "s"} — solid odds of hitting your colors on
                  curve.
                </li>
              )}

              {cmcReduction >= 0.25 && analysis.active_lenses.length > 0 && (
                <li className="rounded-lg border border-emerald-500/20 bg-[#0b1019] px-3 py-2 text-slate-200">
                  Strategy adjustment ({analysis.active_lenses[0].display_name}) lowers your curve
                  from <span className="font-mono">{analysis.raw_avg_cmc.toFixed(2)}</span> CMC to{" "}
                  <span className="font-mono text-emerald-300">
                    {analysis.effective_avg_cmc.toFixed(2)}
                  </span>{" "}
                  Effective eCMC.
                </li>
              )}

              {combos.total_exact_combos > 0 && (
                <li className="rounded-lg border border-emerald-500/20 bg-[#0b1019] px-3 py-2 text-slate-200">
                  Spellbook confirms{" "}
                  <strong className="font-mono text-emerald-300">
                    {combos.total_exact_combos}
                  </strong>{" "}
                  exact combo line{combos.total_exact_combos === 1 ? "" : "s"}
                  {combos.two_card_combos.length > 0
                    ? ` (including ${combos.two_card_combos.length} two-card combo${
                        combos.two_card_combos.length === 1 ? "" : "s"
                      })`
                    : ""}
                  .
                </li>
              )}

              {topCommanderTheme && (
                <li className="rounded-lg border border-emerald-500/20 bg-[#0b1019] px-3 py-2 text-slate-200">
                  Main commander theme:{" "}
                  <strong className="text-sky-300">
                    {formatArchetypeLabel(topCommanderTheme.archetype)}
                  </strong>{" "}
                  ({topCommanderTheme.direct_support.length} supporting card
                  {topCommanderTheme.direct_support.length === 1 ? "" : "s"}).
                </li>
              )}
            </ul>
          )}
        </div>

        <div>
          <p className="mb-2 flex items-center gap-1.5 font-mono text-[11px] uppercase tracking-wider text-rose-300">
            <ShieldAlert className="h-3.5 w-3.5" />
            Watch-Outs &amp; Gaps
          </p>
          {!hasAnyVulnerability ? (
            <p className="rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2 text-slate-400">
              No weak areas (5.5 or lower), color shortages, or anti-synergy flags found.
            </p>
          ) : (
            <ul className="space-y-2">
              {weakPillars.length > 0 && (
                <li className="rounded-lg border border-amber-500/25 bg-[#0b1019] px-3 py-2">
                  <span className="text-slate-300">Weakest areas (5.5 or lower): </span>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {weakPillars.map((p) => (
                      <button
                        key={p.key}
                        type="button"
                        onClick={() => onInspectPillar?.(p.key)}
                        className="rounded border border-amber-500/35 bg-amber-500/10 px-2 py-0.5 font-mono text-[11px] text-amber-300 hover:border-amber-400"
                      >
                        {p.label}: {p.score.toFixed(1)}
                      </button>
                    ))}
                  </div>
                </li>
              )}

              {strainedColors.length > 0 && (
                <li className="rounded-lg border border-rose-500/25 bg-[#0b1019] px-3 py-2 text-slate-200">
                  Tough color requirements in{" "}
                  {strainedColors
                    .map(
                      (c) =>
                        `${c.color} (${c.sources}/${c.recommended_sources} sources, ${(
                          c.prob_1_by_turn_3 * 100
                        ).toFixed(0)}% by Turn 3)`,
                    )
                    .join(", ")}
                  .
                </li>
              )}

              {analysis.anti_synergies.length > 0 && (
                <li className="rounded-lg border border-rose-500/30 bg-[#0b1019] px-3 py-2">
                  <span className="text-rose-200">
                    {analysis.anti_synergies.length} anti-synergy card
                    {analysis.anti_synergies.length === 1 ? "" : "s"} flagged:{" "}
                  </span>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {analysis.anti_synergies.map((card) => (
                      <button
                        key={card.name}
                        type="button"
                        onClick={() => onInspectCard?.(card.name)}
                        className="rounded border border-rose-500/35 bg-rose-500/10 px-2 py-0.5 text-[11px] text-rose-200 hover:border-rose-400"
                      >
                        {card.name} ({card.synergy_delta.toFixed(1)})
                      </button>
                    ))}
                  </div>
                </li>
              )}

              {highPriorityImprovements.map((item, idx) => (
                <li
                  key={`${item.category}-${idx}`}
                  className="rounded-lg border border-amber-500/25 bg-[#0b1019] px-3 py-2 text-slate-200"
                >
                  <strong className="text-amber-300">{item.title}:</strong> {item.description}
                </li>
              ))}

              {hasSimulationWarningRates && simulation && (
                <li className="rounded-lg border border-amber-500/25 bg-[#0b1019] px-3 py-2 text-slate-200">
                  Goldfish hands ({simulation.iterations.toLocaleString()} solo draws) saw{" "}
                  <span className="font-mono text-rose-300">
                    {(simulation.mana_screw_rate * 100).toFixed(1)}%
                  </span>{" "}
                  mana screw /{" "}
                  <span className="font-mono text-rose-300">
                    {(simulation.mana_flood_rate * 100).toFixed(1)}%
                  </span>{" "}
                  mana flood by Turn 5.
                </li>
              )}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}

export function AnalysisCoverageAccordion({
  data,
  engineVersion,
}: Pick<AnalysisExplainabilityPanelProps, "data" | "engineVersion">) {
  const { analysis, combos, combo_warning, simulation, simulation_warning, intelligence } =
    data;

  const allResolved = [...data.commanders, ...data.mainboard];
  const resolvedUniqueCount = allResolved.filter((c) => c.resolved).length;
  const totalUniqueEntries = allResolved.length;

  const intelTruncated = Boolean(
    intelligence && intelligence.total_links > intelligence.links.length,
  );

  const hasDegradedCoverage =
    data.unresolved_cards.length > 0 ||
    Boolean(combo_warning) ||
    data.combos_status === "unavailable" ||
    !simulation;

  const [expanded, setExpanded] = useState(hasDegradedCoverage);

  useEffect(() => {
    setExpanded(hasDegradedCoverage);
  }, [data.deck_hash, hasDegradedCoverage]);

  const combosShortLabel =
    data.combos_status === "unavailable" || combo_warning
      ? "Unavailable"
      : data.combos_status === "skipped"
        ? "Skipped"
        : data.combos_status === "cached" || combos.cached
          ? `Cached (${combos.total_exact_combos})`
          : `Live (${combos.total_exact_combos})`;

  return (
    <div className="rounded-xl border border-slate-800/90 bg-[#0f1520]">
      <button
        type="button"
        onClick={() => setExpanded((v) => !v)}
        aria-expanded={expanded}
        className="flex w-full flex-wrap items-center justify-between gap-3 px-5 py-3.5 text-left transition hover:bg-slate-800/20"
      >
        <div className="flex flex-wrap items-center gap-2">
          <Database
            className={`h-4 w-4 shrink-0 ${
              hasDegradedCoverage ? "text-amber-400" : "text-sky-400"
            }`}
          />
          <span className="text-sm font-semibold text-white">Coverage &amp; Model Limits</span>
          <span
            className={`rounded border px-2 py-0.5 font-mono text-[10px] ${
              data.unresolved_cards.length === 0
                ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                : "border-amber-500/40 bg-amber-500/10 text-amber-300"
            }`}
          >
            Cards: {resolvedUniqueCount}/{totalUniqueEntries} resolved
          </span>
          <span
            className={`rounded border px-2 py-0.5 font-mono text-[10px] ${
              data.combos_status === "unavailable" || combo_warning
                ? "border-amber-500/40 bg-amber-500/10 text-amber-300"
                : "border-slate-700 bg-[#0b1019] text-slate-300"
            }`}
          >
            Combos: {combosShortLabel}
          </span>
          <span
            className={`rounded border px-2 py-0.5 font-mono text-[10px] ${
              simulation
                ? "border-sky-500/35 bg-sky-500/10 text-sky-300"
                : "border-amber-500/40 bg-amber-500/10 text-amber-300"
            }`}
          >
            {simulation ? `Goldfish: ${simulation.iterations.toLocaleString()} hands` : "Static only"}
          </span>
          {(data.engine_version ?? engineVersion) && (
            <span className="rounded border border-slate-800 bg-[#0b1019] px-2 py-0.5 font-mono text-[10px] text-slate-400">
              Engine v{data.engine_version ?? engineVersion}
            </span>
          )}
        </div>

        <span className="inline-flex items-center gap-1 text-xs font-medium text-slate-300">
          <span>{expanded ? "Hide details" : "Show details"}</span>
          {expanded ? (
            <ChevronDown className="h-4 w-4 text-slate-400" />
          ) : (
            <ChevronRight className="h-4 w-4 text-slate-400" />
          )}
        </span>
      </button>

      {expanded && (
        <div className="border-t border-slate-800/80 p-5 pt-4">
          <div className="mb-3 flex items-center justify-between gap-2">
            <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-sky-400">
              Audit &amp; Data Coverage
            </p>
            <MetricExplainer explanation={METRIC_EXPLANATIONS.power_rating} />
          </div>

          <dl className="space-y-2.5 text-xs">
            <div className="flex flex-col justify-between gap-1 rounded-lg border border-slate-800 bg-[#0b1019] px-3.5 py-2.5 sm:flex-row sm:items-center">
              <dt className="text-slate-400">Card Catalog Resolution</dt>
              <dd
                className={`font-mono font-semibold ${
                  data.unresolved_cards.length === 0 ? "text-emerald-300" : "text-amber-300"
                }`}
              >
                {resolvedUniqueCount} / {totalUniqueEntries} unique resolved
                {data.unresolved_cards.length > 0
                  ? ` (${data.unresolved_cards.length} unresolved)`
                  : ""}
              </dd>
            </div>

            <div className="flex flex-col justify-between gap-1 rounded-lg border border-slate-800 bg-[#0b1019] px-3.5 py-2.5 sm:flex-row sm:items-center">
              <dt className="text-slate-400">Card Intelligence Coverage</dt>
              <dd className="font-mono text-slate-200">
                {intelligence ? (
                  <>
                    {intelligence.profiles.length} profiled · {intelligence.links.length}
                    {intelTruncated ? `/${intelligence.total_links} (truncated)` : ""} links
                    {intelligence.skipped.length > 0
                      ? ` · ${intelligence.skipped.length} skipped`
                      : ""}
                  </>
                ) : (
                  <span className="text-amber-300">Unavailable (deck &gt;100 or legacy)</span>
                )}
              </dd>
            </div>

            <div className="flex flex-col justify-between gap-1 rounded-lg border border-slate-800 bg-[#0b1019] px-3.5 py-2.5 sm:flex-row sm:items-center">
              <dt className="text-slate-400">Spellbook Combo Coverage</dt>
              <dd className="font-mono text-slate-200">
                {data.combos_status === "unavailable" || combo_warning ? (
                  <span className="text-amber-300">Lookup Unavailable (Coverage Unknown)</span>
                ) : data.combos_status === "skipped" ? (
                  <span className="text-slate-400">Lookup Skipped (Draft / Incomplete Deck)</span>
                ) : (
                  <span className="text-emerald-300">
                    {data.combos_status === "cached" || combos.cached
                      ? "Cached Match"
                      : "Live Spellbook"}{" "}
                    · {combos.total_exact_combos} exact / {combos.total_near_combos} near
                  </span>
                )}
              </dd>
            </div>

            <div className="flex flex-col justify-between gap-1 rounded-lg border border-slate-800 bg-[#0b1019] px-3.5 py-2.5 sm:flex-row sm:items-center">
              <dt className="text-slate-400">Goldfish Simulation</dt>
              <dd className="font-mono text-slate-200">
                {simulation ? (
                  <span className="text-sky-300">
                    {simulation.iterations.toLocaleString()} solo hands ({simulation.turns} turns) ·{" "}
                    {simulation.lens_payoff_rate === null
                      ? "Payoff Unmodeled"
                      : "Payoff Modeled"}
                  </span>
                ) : (
                  <span className="text-amber-300">Static Analysis Only</span>
                )}
              </dd>
            </div>

            <div className="rounded-lg border border-slate-800 bg-[#0b1019] px-3.5 py-2.5 text-[11px] leading-relaxed text-slate-400">
              <div className="mb-1 flex items-center justify-between text-slate-300">
                <span className="inline-flex items-center gap-1.5 font-medium">
                  <AlertTriangle className="h-3.5 w-3.5 text-amber-400" />
                  Model Boundaries
                </span>
                {(data.engine_version || engineVersion || data.formula_version) && (
                  <span className="font-mono text-[10px] text-slate-500">
                    {data.engine_version ?? engineVersion
                      ? `Engine v${data.engine_version ?? engineVersion}`
                      : ""}
                    {data.formula_version
                      ? `${data.engine_version ?? engineVersion ? " · " : ""}Formula ${data.formula_version}`
                      : ""}
                  </span>
                )}
              </div>
              <p>
                Power Rating reflects the 6 static deck breakdown scores (
                <span className="font-mono text-slate-300">
                  used_simulation={String(analysis.used_simulation)}
                </span>
                ). {simulation_warning ? `${simulation_warning} ` : ""}Solo Goldfish hands and Card
                Intelligence signals are shown for transparency and do not model opponents, stack
                interaction, combat, or game win probabilities.
              </p>
            </div>
          </dl>
        </div>
      )}
    </div>
  );
}

export function AnalysisExplainabilityPanel({
  data,
  engineVersion,
  onInspectPillar,
  onInspectCard,
}: AnalysisExplainabilityPanelProps) {
  return (
    <section className="grid gap-4 lg:grid-cols-2">
      <StrengthsWatchoutsCard
        data={data}
        onInspectPillar={onInspectPillar}
        onInspectCard={onInspectCard}
      />
      <AnalysisCoverageAccordion data={data} engineVersion={engineVersion} />
    </section>
  );
}
