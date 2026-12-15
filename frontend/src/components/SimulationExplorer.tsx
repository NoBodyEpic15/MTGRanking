import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Compass,
  Droplets,
  Gauge,
  HelpCircle,
  Layers,
  ShieldAlert,
  Sparkles,
  XCircle,
} from "lucide-react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { MANA_COLOR_META } from "../lib/cards";
import {
  FUTURE_SIMULATION_SCENARIOS,
  GOLDFISH_V1_ASSUMPTIONS,
  type SimulationTurnRow,
  buildTurnManaRows,
  computeLandFailureBreakdown,
  computeOpeningHandBreakdown,
  extractEventCurveCheckpoints,
  formatEventCheckpointRange,
  formatSimRate,
  formatSimTurn,
  getScenarioResult,
  summarizeModeledInputs,
} from "../lib/simulation";
import type { DeckAnalyzeResponse, PillarKey } from "../types/api";
import { METRIC_EXPLANATIONS, MetricExplainer } from "./MetricExplainer";

interface SimulationExplorerProps {
  data: DeckAnalyzeResponse;
  onInspectCard?: (cardName: string) => void;
  onInspectPillar?: (key: PillarKey) => void;
}

function SimulationTurnTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: Array<{ payload?: SimulationTurnRow }>;
}) {
  if (!active || !payload || payload.length === 0) return null;
  const row = payload[0]?.payload;
  if (!row) return null;

  return (
    <div className="rounded-lg border border-slate-700 bg-[#0b1019] px-3 py-2 text-xs text-slate-100 shadow-xl">
      <p className="font-mono font-semibold text-white">Turn T{row.turn}</p>
      <div className="mt-1 space-y-0.5 font-mono text-[11px]">
        <p className="text-sky-300">
          P75 (Upper Quartile): {row.p75_mana !== null ? row.p75_mana.toFixed(1) : "Unknown"}
        </p>
        <p className="text-emerald-300">Mean Mana: {row.avg_mana.toFixed(2)}</p>
        <p className="text-slate-300">
          P25 (Lower Quartile): {row.p25_mana !== null ? row.p25_mana.toFixed(1) : "Unknown"}
        </p>
        <p className="border-t border-slate-800 pt-1 text-slate-400">
          vs 1 Land/Turn Baseline ({row.baseline_mana}):{" "}
          <span className={row.delta_vs_baseline >= 0 ? "text-emerald-300" : "text-rose-300"}>
            {row.delta_vs_baseline >= 0 ? "+" : ""}
            {row.delta_vs_baseline.toFixed(2)}
          </span>
        </p>
      </div>
    </div>
  );
}

export function SimulationExplorer({
  data,
  onInspectCard,
  onInspectPillar,
}: SimulationExplorerProps) {
  const { simulation, simulation_warning, analysis } = data;
  const inputs = summarizeModeledInputs(data);
  const horizon = simulation ? simulation.turns || simulation.mana_by_turn.length || 10 : 10;
  const speedPillar = analysis.pillars.find((p) => p.key === "effective_speed");

  const turnRows = simulation ? buildTurnManaRows(simulation) : [];
  const handBreakdown = simulation ? computeOpeningHandBreakdown(simulation) : null;
  const landBreakdown = simulation ? computeLandFailureBreakdown(simulation) : null;
  const commanderCheckpoints = extractEventCurveCheckpoints(simulation?.commander_event);
  const payoffCheckpoints = extractEventCurveCheckpoints(simulation?.payoff_event);
  const hasEventCurves = commanderCheckpoints.length > 0 || payoffCheckpoints.length > 0;
  const liveScenarioCount = FUTURE_SIMULATION_SCENARIOS.filter((slot) =>
    Boolean(getScenarioResult(simulation, slot.id)),
  ).length;

  return (
    <div className="space-y-6">
      {/* Header & Status Banner */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5 sm:p-6">
        <div className="flex flex-col gap-4 border-b border-slate-800/80 pb-4 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <Gauge
                className={`h-4.5 w-4.5 ${simulation ? "text-emerald-400" : "text-amber-400"}`}
              />
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-emerald-400">
                Simulation Explorer · Goldfish Telemetry
              </p>
              <MetricExplainer
                explanation={METRIC_EXPLANATIONS.goldfish_simulation}
                align="left"
              />
            </div>
            <h3 className="mt-1 text-lg font-semibold text-white">
              {simulation
                ? "Opening Hands, Mana Velocity & Strategy Timing"
                : "Static Analysis Only — Simulation Unavailable"}
            </h3>
            <p className="mt-1 max-w-3xl text-xs leading-relaxed text-slate-400">
              {simulation
                ? `Evaluates unopposed solitaire draws across ${simulation.iterations.toLocaleString()} Monte Carlo trials (T1–T${horizon}${
                    simulation.seed !== null ? `, deterministic seed ${simulation.seed}` : ""
                  }). Results measure resource consistency and timing—not multiplayer win rates.`
                : simulation_warning ??
                  "Goldfish simulation requires a resolved 100-card deck with 1 or 2 commanders."}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`rounded border px-2.5 py-1 font-mono text-[11px] uppercase ${
                simulation
                  ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                  : "border-amber-500/40 bg-amber-500/12 text-amber-300"
              }`}
            >
              {simulation
                ? `${simulation.iterations.toLocaleString()} Runs · Seed ${simulation.seed ?? "Auto"}`
                : "Static Reference Active"}
            </span>
            <span className="rounded border border-slate-700 bg-[#0b1019] px-2.5 py-1 font-mono text-[11px] text-slate-300">
              Power Rating: Static Score Kept
            </span>
          </div>
        </div>

        {/* Summary KPI Strip */}
        {simulation ? (
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3.5">
              <div className="flex items-center justify-between gap-2 text-xs text-slate-400">
                <span>Opening 7 Keepable</span>
                <span className="font-mono text-[10px] text-slate-500">2–4 lands</span>
              </div>
              <p className="mt-1.5 font-mono text-2xl font-bold text-emerald-300">
                {formatSimRate(simulation.keepable_hand_rate)}
              </p>
              <p className="mt-1 font-mono text-[11px] text-slate-400">
                Free mulligan redraws: {formatSimRate(handBreakdown?.redrawRate)}
              </p>
            </div>

            <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3.5">
              <div className="flex items-center justify-between gap-2 text-xs text-slate-400">
                <span>Screw / Flood (T5)</span>
                <span className="font-mono text-[10px] text-slate-500">First 12 cards</span>
              </div>
              <p className="mt-1.5 font-mono text-2xl font-bold text-rose-300">
                {formatSimRate(simulation.mana_screw_rate)}{" "}
                <span className="text-sm font-normal text-slate-500">/</span>{" "}
                {formatSimRate(simulation.mana_flood_rate)}
              </p>
              <p className="mt-1 font-mono text-[11px] text-slate-400">
                &lt;3 lands (screw) · 7+ lands (flood)
              </p>
            </div>

            <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3.5">
              <div className="flex items-center justify-between gap-2 text-xs text-slate-400">
                <span>Commander Cast (T1–T{horizon})</span>
                <span className="font-mono text-[10px] text-slate-500">
                  {inputs.lowestCommanderCmc !== null ? `CMC ${inputs.lowestCommanderCmc}` : "N/A"}
                </span>
              </div>
              <p className="mt-1.5 font-mono text-2xl font-bold text-sky-300">
                {formatSimRate(simulation.commander_cast_rate, { zeroLabel: "0.0% (0 hits)" })}
              </p>
              <p className="mt-1 font-mono text-[11px] text-slate-400">
                {simulation.commander_cast_rate === 0
                  ? `No casts inside T1–T${horizon}`
                  : `Avg when reached: ${formatSimTurn(simulation.avg_commander_cast_turn)}`}
              </p>
            </div>

            <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3.5">
              <div className="flex items-center justify-between gap-2 text-xs text-slate-400">
                <span>Lens Payoff (T1–T{horizon})</span>
                <span className="font-mono text-[10px] text-slate-500">
                  {inputs.payoffs.length} modeled
                </span>
              </div>
              {simulation.lens_payoff_rate === null ||
              simulation.lens_payoff_rate === undefined ||
              Number.isNaN(simulation.lens_payoff_rate) ? (
                <>
                  <p className="mt-1.5 font-mono text-2xl font-bold text-slate-300">Unavailable</p>
                  <p className="mt-1 font-mono text-[11px] text-slate-500">
                    No modeled nonland payoff card in deck
                  </p>
                </>
              ) : (
                <>
                  <p className="mt-1.5 font-mono text-2xl font-bold text-amber-300">
                    {formatSimRate(simulation.lens_payoff_rate, { zeroLabel: "0.0% (0 hits)" })}
                  </p>
                  <p className="mt-1 font-mono text-[11px] text-slate-400">
                    {simulation.lens_payoff_rate === 0
                      ? `No payoff casts inside T1–T${horizon}`
                      : `Avg when reached: ${formatSimTurn(simulation.avg_lens_payoff_turn)}`}
                  </p>
                </>
              )}
            </div>
          </div>
        ) : (
          <div className="mt-4 space-y-4 rounded-xl border border-amber-500/35 bg-[#0b1019] p-4">
            <div className="flex items-start gap-3">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-400" />
              <div>
                <p className="text-sm font-semibold text-amber-200">
                  Goldfish Simulation Did Not Run — All Simulated Metrics Report Unknown
                </p>
                <p className="mt-1 text-xs leading-relaxed text-slate-300">
                  No synthetic fallback statistics are generated when a list is incomplete or
                  contains unresolved cards. Complete a legal 100-card list with 1 or 2 resolved
                  commanders to run the Monte Carlo engine.
                </p>
              </div>
            </div>

            <div className="grid gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
              {[
                "Sample Size",
                "Keepable Hand",
                "Screw / Flood",
                "Commander Reach",
                "Payoff Reach",
                "Combo Assembly",
              ].map((label) => (
                <div
                  key={label}
                  className="rounded-lg border border-slate-800 bg-[#0f1520] px-3 py-2.5"
                >
                  <span className="text-[11px] text-slate-400">{label}</span>
                  <p className="mt-0.5 font-mono text-sm font-semibold text-slate-300">Unknown</p>
                </div>
              ))}
            </div>

            {speedPillar && (
              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-800 pt-3 text-xs">
                <div className="flex items-center gap-2 text-slate-300">
                  <Sparkles className="h-4 w-4 text-amber-400" />
                  <span>
                    Static <span className="font-semibold text-white">Effective Speed</span>{" "}
                    pillar active:{" "}
                    <span className="font-mono font-semibold text-amber-300">
                      {speedPillar.score.toFixed(1)} / 10
                    </span>{" "}
                    — {speedPillar.summary}
                  </span>
                </div>
                {onInspectPillar && (
                  <button
                    type="button"
                    onClick={() => onInspectPillar("effective_speed")}
                    className="rounded border border-slate-700 bg-[#0f1520] px-2.5 py-1 font-medium text-amber-300 transition hover:border-amber-500/45"
                  >
                    Inspect Speed Formula
                  </button>
                )}
              </div>
            )}
          </div>
        )}
      </section>

      {/* Turn-by-Turn Mana Development & Numeric Table */}
      {simulation && turnRows.length > 0 && (
        <section className="grid gap-4 lg:grid-cols-12">
          <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5 lg:col-span-7">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-sky-400">
                  Turn-by-Turn Resource Trajectory
                </p>
                <h3 className="mt-0.5 text-base font-semibold text-white">
                  Mana Availability Quartiles (P25 / Mean / P75)
                </h3>
              </div>
              <span className="font-mono text-[11px] text-slate-400">
                vs 1 Land/Turn Dotted Baseline
              </span>
            </div>

            <div className="mt-3 h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart
                  data={turnRows}
                  margin={{ top: 12, right: 12, left: -16, bottom: 4 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                  <XAxis
                    dataKey="turn"
                    stroke="#94a3b8"
                    tickFormatter={(v) => `T${v}`}
                    tick={{ fill: "#94a3b8", fontSize: 12 }}
                  />
                  <YAxis
                    allowDecimals={false}
                    stroke="#94a3b8"
                    tick={{ fill: "#64748b", fontSize: 11 }}
                  />
                  <Tooltip content={<SimulationTurnTooltip />} />
                  <Legend wrapperStyle={{ fontSize: "11px", color: "#cbd5e1" }} />
                  <Area
                    type="monotone"
                    dataKey="iqr_base"
                    stackId="iqr"
                    stroke="none"
                    fill="transparent"
                    legendType="none"
                    isAnimationActive={false}
                  />
                  <Area
                    type="monotone"
                    dataKey="iqr_spread"
                    stackId="iqr"
                    stroke="none"
                    fill="#10b981"
                    fillOpacity={0.18}
                    legendType="none"
                    isAnimationActive={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="baseline_mana"
                    name="1 Land/Turn Baseline"
                    stroke="#475569"
                    strokeDasharray="2 4"
                    strokeWidth={1.5}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="p75_mana"
                    name="P75 (Upper Quartile)"
                    stroke="#38bdf8"
                    strokeDasharray="4 4"
                    strokeWidth={1.75}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="avg_mana"
                    name="Mean Mana"
                    stroke="#10b981"
                    strokeWidth={2.5}
                    dot={{ r: 2.5, fill: "#10b981" }}
                  />
                  <Line
                    type="monotone"
                    dataKey="p25_mana"
                    name="P25 (Lower Quartile)"
                    stroke="#94a3b8"
                    strokeDasharray="4 4"
                    strokeWidth={1.75}
                    dot={false}
                  />
                </ComposedChart>
              </ResponsiveContainer>
            </div>

            <div className="mt-3 grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
              {[
                { label: "T2 Mean", value: simulation.avg_mana_t2 },
                { label: "T3 Mean", value: simulation.avg_mana_t3 },
                { label: "T4 Mean", value: simulation.avg_mana_t4 },
                { label: "T5 Mean", value: simulation.avg_mana_t5 },
              ].map((item) => (
                <div
                  key={item.label}
                  className="rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2"
                >
                  <span className="text-[11px] text-slate-400">{item.label}</span>
                  <p className="font-mono text-sm font-semibold text-white">
                    {item.value.toFixed(2)} mana
                  </p>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5 lg:col-span-5">
            <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-slate-400">
              Exact Probability Quartiles
            </p>
            <h3 className="mt-0.5 text-base font-semibold text-white">Turn-by-Turn Distribution</h3>

            <div className="mt-3 overflow-x-auto">
              <table className="w-full min-w-[320px] border-collapse text-left font-mono text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-[11px] text-slate-400">
                    <th className="py-2 pr-2 font-medium">Turn</th>
                    <th className="py-2 px-2 text-right font-medium">P25</th>
                    <th className="py-2 px-2 text-right font-medium">Mean</th>
                    <th className="py-2 px-2 text-right font-medium">P75</th>
                    <th className="py-2 pl-2 text-right font-medium">vs T</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {turnRows.map((row) => (
                    <tr key={row.turn} className="hover:bg-[#0b1019]/70">
                      <td className="py-2 pr-2 font-semibold text-slate-200">T{row.turn}</td>
                      <td className="py-2 px-2 text-right text-slate-400">
                        {row.p25_mana !== null ? row.p25_mana.toFixed(1) : "Unknown"}
                      </td>
                      <td className="py-2 px-2 text-right font-semibold text-emerald-300">
                        {row.avg_mana.toFixed(2)}
                      </td>
                      <td className="py-2 px-2 text-right text-sky-300">
                        {row.p75_mana !== null ? row.p75_mana.toFixed(1) : "Unknown"}
                      </td>
                      <td
                        className={`py-2 pl-2 text-right ${
                          row.delta_vs_baseline >= 0 ? "text-emerald-300" : "text-rose-300"
                        }`}
                      >
                        {row.delta_vs_baseline >= 0 ? "+" : ""}
                        {row.delta_vs_baseline.toFixed(2)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      )}

      {/* Opening Hand Behavior, Land Distribution & Strategy Timing */}
      {simulation && handBreakdown && landBreakdown && (
        <section className="grid gap-4 lg:grid-cols-2">
          {/* Opening Hand & Mulligan + Turn-5 Land Buckets */}
          <div className="space-y-4 rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-amber-400">
                Mulligan &amp; Early Land Variance
              </p>
              <h3 className="mt-0.5 text-base font-semibold text-white">
                Opening Hand Consistency &amp; Failure Rates
              </h3>
            </div>

            <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-4">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="font-medium text-slate-200">
                  Opening 7 Keepability (2–4 Lands Heuristic)
                </span>
                <span className="font-mono text-emerald-300">
                  {formatSimRate(handBreakdown.keepableRate)} natural keeps
                </span>
              </div>
              <div className="mt-2.5 flex h-3 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className="bg-emerald-500/80 transition-all"
                  style={{ width: `${(handBreakdown.keepableRate * 100).toFixed(1)}%` }}
                  title={`Natural keeps: ${formatSimRate(handBreakdown.keepableRate)}`}
                />
                <div
                  className="bg-amber-500/75 transition-all"
                  style={{ width: `${(handBreakdown.redrawRate * 100).toFixed(1)}%` }}
                  title={`Free mulligan redraws: ${formatSimRate(handBreakdown.redrawRate)}`}
                />
              </div>
              <div className="mt-2 flex flex-wrap justify-between gap-2 font-mono text-[11px] text-slate-400">
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-emerald-400" />
                  Keep 2–4 lands: {formatSimRate(handBreakdown.keepableRate)}
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-amber-400" />
                  Free mulligan (&lt;2 or &gt;4 lands): {formatSimRate(handBreakdown.redrawRate)}
                </span>
              </div>
            </div>

            <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-4">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="font-medium text-slate-200">
                  Turn-5 Land Count Distribution (Post-Mulligan, First 12 Cards)
                </span>
                <span className="font-mono text-sky-300">
                  {formatSimRate(landBreakdown.balancedRate)} balanced (3–6)
                </span>
              </div>
              <div className="mt-2.5 flex h-3 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className="bg-rose-500/85 transition-all"
                  style={{ width: `${(landBreakdown.screwRate * 100).toFixed(1)}%` }}
                  title={`Mana screw (<3 lands): ${formatSimRate(landBreakdown.screwRate)}`}
                />
                <div
                  className="bg-sky-500/80 transition-all"
                  style={{ width: `${(landBreakdown.balancedRate * 100).toFixed(1)}%` }}
                  title={`Balanced (3–6 lands): ${formatSimRate(landBreakdown.balancedRate)}`}
                />
                <div
                  className="bg-amber-500/80 transition-all"
                  style={{ width: `${(landBreakdown.floodRate * 100).toFixed(1)}%` }}
                  title={`Mana flood (7+ lands): ${formatSimRate(landBreakdown.floodRate)}`}
                />
              </div>
              <div className="mt-2 grid grid-cols-3 gap-2 font-mono text-[11px]">
                <div className="text-rose-300">
                  Screw (&lt;3): {formatSimRate(landBreakdown.screwRate)}
                </div>
                <div className="text-center text-sky-300">
                  Balanced (3–6): {formatSimRate(landBreakdown.balancedRate)}
                </div>
                <div className="text-right text-amber-300">
                  Flood (7+): {formatSimRate(landBreakdown.floodRate)}
                </div>
              </div>
            </div>
          </div>

          {/* Strategy Execution, Payoff Timing & Unmeasured Metrics */}
          <div className="space-y-4 rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-emerald-400">
                Strategy Execution &amp; Event Coverage
              </p>
              <h3 className="mt-0.5 text-base font-semibold text-white">
                Commander Timing, Modeled Lens Roles &amp; Gaps
              </h3>
            </div>

            <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="font-medium text-slate-200">Modeled Commanders</span>
                <span className="font-mono text-[11px] text-slate-400">
                  {inputs.lowestCommanderCmc !== null
                    ? `Target cast CMC: ${inputs.lowestCommanderCmc}`
                    : "No commander"}
                </span>
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {inputs.commanderNames.map((name) => (
                  <button
                    key={name}
                    type="button"
                    onClick={() => onInspectCard?.(name)}
                    className="rounded border border-sky-500/35 bg-sky-500/10 px-2.5 py-1 text-xs font-medium text-sky-200 transition hover:border-amber-400"
                  >
                    {name}
                  </button>
                ))}
              </div>
              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                <div className="rounded border border-slate-800/80 bg-[#0f1520] p-2.5">
                  <span className="text-[11px] text-slate-400">Modeled Enablers</span>
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {inputs.enablers.length === 0 ? (
                      <span className="font-mono text-[11px] text-slate-500">None in deck</span>
                    ) : (
                      inputs.enablers.slice(0, 8).map((name) => (
                        <button
                          key={name}
                          type="button"
                          onClick={() => onInspectCard?.(name)}
                          className="rounded border border-slate-700 bg-slate-800/80 px-1.5 py-0.5 text-[11px] text-slate-200 hover:border-sky-400"
                        >
                          {name}
                        </button>
                      ))
                    )}
                    {inputs.enablers.length > 8 && (
                      <span className="font-mono text-[11px] text-slate-500">
                        +{inputs.enablers.length - 8} more
                      </span>
                    )}
                  </div>
                </div>

                <div className="rounded border border-slate-800/80 bg-[#0f1520] p-2.5">
                  <span className="text-[11px] text-slate-400">Modeled Payoffs</span>
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {inputs.payoffs.length === 0 ? (
                      <span className="font-mono text-[11px] text-slate-500">
                        None (yields Unavailable)
                      </span>
                    ) : (
                      inputs.payoffs.slice(0, 8).map((name) => (
                        <button
                          key={name}
                          type="button"
                          onClick={() => onInspectCard?.(name)}
                          className="rounded border border-amber-500/35 bg-amber-500/10 px-1.5 py-0.5 text-[11px] text-amber-200 hover:border-amber-400"
                        >
                          {name}
                        </button>
                      ))
                    )}
                    {inputs.payoffs.length > 8 && (
                      <span className="font-mono text-[11px] text-slate-500">
                        +{inputs.payoffs.length - 8} more
                      </span>
                    )}
                  </div>
                </div>
              </div>
            </div>

            <div className="grid gap-2.5 sm:grid-cols-3">
              <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3">
                <span className="text-[11px] text-slate-400">Combo Assembly (v1)</span>
                <p className="mt-0.5 font-mono text-sm font-semibold text-slate-300">
                  {formatSimTurn(simulation.avg_combo_assembly_turn)}
                </p>
                <p className="mt-0.5 text-[10px] text-slate-500">Pending tutor/combo engine</p>
              </div>
              <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3">
                <span className="text-[11px] text-slate-400">Simulated T3 Color Hit</span>
                <p className="mt-0.5 font-mono text-sm font-semibold text-slate-300">
                  {formatSimRate(simulation.color_hit_rate_t3)}
                </p>
                <p className="mt-0.5 text-[10px] text-slate-500">
                  See Analytical Fixing below
                </p>
              </div>
              <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3">
                <span className="text-[11px] text-slate-400">Wilson 95% CIs / By-T4</span>
                {commanderCheckpoints.length > 0 ? (
                  (() => {
                    const t4 =
                      commanderCheckpoints.find((cp) => cp.turn === 4) ?? commanderCheckpoints[0];
                    return (
                      <>
                        <p className="mt-0.5 font-mono text-sm font-semibold text-emerald-300">
                          T{t4.turn}: {formatSimRate(t4.rate)}
                        </p>
                        <p className="mt-0.5 font-mono text-[10px] text-slate-400">
                          95% Wilson CI: {formatEventCheckpointRange(t4)}
                        </p>
                      </>
                    );
                  })()
                ) : (
                  <>
                    <p className="mt-0.5 font-mono text-sm font-semibold text-slate-300">
                      Not Exported
                    </p>
                    <p className="mt-0.5 text-[10px] text-slate-500">
                      Requested from API (EventCurve)
                    </p>
                  </>
                )}
              </div>
            </div>

            {hasEventCurves && (
              <div className="rounded-lg border border-emerald-500/25 bg-[#0b1019] p-3.5 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-[10px] uppercase tracking-wider text-emerald-300">
                    Fixed-Horizon EventCurve Checkpoints · 95% Wilson CIs
                  </span>
                  <span className="text-[10px] text-slate-400">
                    Sampling uncertainty only (not win probability or opponent interaction)
                  </span>
                </div>
                <div className="mt-2.5 grid gap-3 sm:grid-cols-2">
                  {simulation.commander_event && commanderCheckpoints.length > 0 && (
                    <div className="rounded border border-slate-800 bg-[#0f1520] p-2.5">
                      <div className="flex items-center justify-between gap-2 text-[11px]">
                        <span className="font-semibold text-sky-200">Commander Cast Curve</span>
                        <span className="font-mono text-[10px] text-slate-400">
                          Median{" "}
                          {simulation.commander_event.median_turn !== null
                            ? `T${simulation.commander_event.median_turn}`
                            : "Unknown"}{" "}
                          · Wait {simulation.commander_event.waiting_turns.toFixed(2)}T
                        </span>
                      </div>
                      <div className="mt-2 flex flex-wrap gap-1.5 font-mono text-[10px]">
                        {commanderCheckpoints.map((cp) => (
                          <span
                            key={`cmd-cp-${cp.turn}`}
                            className="rounded border border-sky-500/30 bg-sky-500/10 px-2 py-1 text-sky-200"
                          >
                            T{cp.turn}: {formatSimRate(cp.rate)} ({formatEventCheckpointRange(cp)})
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {simulation.payoff_event && payoffCheckpoints.length > 0 && (
                    <div className="rounded border border-slate-800 bg-[#0f1520] p-2.5">
                      <div className="flex items-center justify-between gap-2 text-[11px]">
                        <span className="font-semibold text-amber-200">Lens Payoff Curve</span>
                        <span className="font-mono text-[10px] text-slate-400">
                          Median{" "}
                          {simulation.payoff_event.median_turn !== null
                            ? `T${simulation.payoff_event.median_turn}`
                            : "Unknown"}{" "}
                          · Wait {simulation.payoff_event.waiting_turns.toFixed(2)}T
                        </span>
                      </div>
                      <div className="mt-2 flex flex-wrap gap-1.5 font-mono text-[10px]">
                        {payoffCheckpoints.map((cp) => (
                          <span
                            key={`pay-cp-${cp.turn}`}
                            className="rounded border border-amber-500/30 bg-amber-500/10 px-2 py-1 text-amber-200"
                          >
                            T{cp.turn}: {formatSimRate(cp.rate)} ({formatEventCheckpointRange(cp)})
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </section>
      )}

      {/* Analytical Companion (Hypergeometric Color Fixing & Modeled Counts) */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3.5">
          <div className="flex items-center gap-2">
            <Droplets className="h-4 w-4 text-sky-400" />
            <div>
              <h3 className="text-base font-semibold text-white">
                Analytical Mana &amp; Hypergeometric Fixing Reference
              </h3>
              <p className="text-xs text-slate-400">
                Computed deterministically from deck composition (because v1 goldfish drops lands by
                untapped speed without color pip simulation).
              </p>
            </div>
          </div>
          <span className="rounded border border-sky-500/35 bg-sky-500/10 px-2 py-0.5 font-mono text-[10px] uppercase text-sky-300">
            Analytical Reference · Not Simulated in v1
          </span>
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3">
            <span className="text-[11px] text-slate-400">Lands &amp; Untapped Share</span>
            <p className="mt-1 font-mono text-sm font-semibold text-white">
              {inputs.totalLands} lands · {(inputs.untappedLandRatio * 100).toFixed(0)}% untapped
            </p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3">
            <span className="text-[11px] text-slate-400">Ramp &amp; Fast Mana Tagged</span>
            <p className="mt-1 font-mono text-sm font-semibold text-white">
              {inputs.rampCount} ramp · {inputs.fastManaCount} fast mana
            </p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3">
            <span className="text-[11px] text-slate-400">Effective Mana Curve</span>
            <p className="mt-1 font-mono text-sm font-semibold text-emerald-300">
              {inputs.rawAvgCmc.toFixed(2)} raw -&gt; {inputs.effectiveAvgCmc.toFixed(2)} eCMC
            </p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3">
            <span className="text-[11px] text-slate-400">Card Draw Tagged (Not in v1 Sim)</span>
            <p className="mt-1 font-mono text-sm font-semibold text-slate-200">
              {inputs.drawCount} draw spells/engines
            </p>
          </div>
        </div>

        {analysis.color_fixing.length > 0 && (
          <div className="mt-3 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
            {analysis.color_fixing.map((metric) => {
              const colorMeta = MANA_COLOR_META[metric.color] ?? MANA_COLOR_META.C;
              return (
                <div
                  key={metric.color}
                  className="rounded-lg border border-slate-800 bg-[#0b1019] p-3 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 font-medium text-slate-100">
                      <span
                        className={`inline-flex h-4.5 w-4.5 items-center justify-center rounded-full border font-mono text-[9px] font-bold ${colorMeta.badgeClass}`}
                      >
                        {metric.color}
                      </span>
                      {colorMeta.name}
                    </span>
                    <span className="font-mono text-[11px] text-slate-400">
                      {metric.sources}/{metric.recommended_sources}
                    </span>
                  </div>
                  <div className="mt-2 space-y-0.5 font-mono text-[11px] text-slate-400">
                    <p>T3 (1 pip): {(metric.prob_1_by_turn_3 * 100).toFixed(1)}%</p>
                    <p>T4 (2 pips): {(metric.prob_2_by_turn_4 * 100).toFixed(1)}%</p>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Model Assumptions & Limitations */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
        <div className="flex items-center gap-2 border-b border-slate-800/80 pb-3">
          <HelpCircle className="h-4 w-4 text-amber-400" />
          <h3 className="text-base font-semibold text-white">
            Goldfish Model Assumptions &amp; Known Limitations
          </h3>
        </div>

        <div className="mt-4 grid gap-4 md:grid-cols-2">
          <div className="rounded-lg border border-emerald-500/25 bg-[#0b1019] p-4">
            <h4 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-emerald-300">
              <CheckCircle2 className="h-4 w-4" />
              What Goldfish v1 Models
            </h4>
            <ul className="mt-2.5 space-y-2 text-xs leading-relaxed text-slate-300">
              {GOLDFISH_V1_ASSUMPTIONS.modeled.map((item) => (
                <li key={item} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-400" />
                  <span>{item}</span>
                </li>
              ))}
              {hasEventCurves && (
                <li className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-400" />
                  <span>
                    Exports fixed-horizon EventCurve reach checkpoints, restricted waiting turns,
                    median turns, and 95% Wilson Monte Carlo sampling intervals.
                  </span>
                </li>
              )}
            </ul>
          </div>

          <div className="rounded-lg border border-amber-500/25 bg-[#0b1019] p-4">
            <h4 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-amber-300">
              <XCircle className="h-4 w-4" />
              What Goldfish v1 Does Not Model
            </h4>
            <ul className="mt-2.5 space-y-2 text-xs leading-relaxed text-slate-300">
              {GOLDFISH_V1_ASSUMPTIONS.notModeled
                .filter((item) => !(hasEventCurves && item.includes("Wilson confidence intervals")))
                .map((item) => (
                  <li key={item} className="flex items-start gap-2">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-400" />
                    <span>{item}</span>
                  </li>
                ))}
            </ul>
          </div>
        </div>
      </section>

      {/* Extensible Future Simulation Scenarios (Zero Fabricated Metrics) */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-800/80 pb-3.5">
          <div>
            <div className="flex items-center gap-2">
              <Compass className="h-4 w-4 text-sky-400" />
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-sky-400">
                Extensible Architecture · V2+ Engine Hooks
              </p>
            </div>
            <h3 className="mt-0.5 text-base font-semibold text-white">
              {liveScenarioCount > 0
                ? "Simulation Scenarios & Stress Diagnostics"
                : "Planned Simulation Scenarios (Awaiting Backend API Exposure)"}
            </h3>
            <p className="mt-1 text-xs text-slate-400">
              Typed scenario slots prepared for `SequencedSimulator` and multiplayer table runs.
              Live diagnostics do not change Power Rating, and unexported slots show zero
              fabricated numbers.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {liveScenarioCount > 0 && (
              <span className="rounded border border-emerald-500/35 bg-emerald-500/10 px-2.5 py-1 font-mono text-[10px] uppercase text-emerald-300">
                {liveScenarioCount} Live Diagnostic{liveScenarioCount === 1 ? "" : "s"}
              </span>
            )}
            <span className="rounded border border-slate-700 bg-[#0b1019] px-2.5 py-1 font-mono text-[10px] uppercase text-slate-400">
              0 Fabricated Metrics
            </span>
          </div>
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {FUTURE_SIMULATION_SCENARIOS.map((slot) => {
            const liveScenario = getScenarioResult(simulation, slot.id);
            return (
              <div
                key={slot.id}
                className={`flex flex-col justify-between rounded-lg border p-4 ${
                  liveScenario
                    ? "border-emerald-500/40 bg-[#0b1019]"
                    : "border-dashed border-slate-700/80 bg-[#0b1019]"
                }`}
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-[10px] uppercase tracking-wider text-slate-400">
                      {slot.category}
                    </span>
                    {liveScenario ? (
                      <span className="inline-flex items-center gap-1 rounded border border-emerald-500/40 bg-emerald-500/15 px-1.5 py-0.5 font-mono text-[10px] text-emerald-300">
                        <CheckCircle2 className="h-3 w-3" />
                        Live Diagnostic
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-800/70 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                        <Clock className="h-3 w-3 text-slate-400" />
                        Awaiting API
                      </span>
                    )}
                  </div>
                  <h4 className="mt-2 flex items-center gap-1.5 text-sm font-semibold text-slate-100">
                    {slot.id === "commander_removal" || slot.id === "boardwipe_recovery" ? (
                      <ShieldAlert className="h-4 w-4 shrink-0 text-amber-400" />
                    ) : (
                      <Activity className="h-4 w-4 shrink-0 text-sky-400" />
                    )}
                    {slot.title}
                  </h4>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
                    {slot.description}
                  </p>
                </div>

                {liveScenario ? (
                  <div className="mt-3 space-y-2 border-t border-slate-800/80 pt-2.5 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-1 font-mono text-[10px]">
                      <span className="text-slate-400">
                        {liveScenario.iterations.toLocaleString()} runs
                      </span>
                      <span className="rounded border border-slate-700 bg-[#0f1520] px-1.5 py-0.5 text-slate-300">
                        Does Not Affect Power Rating
                      </span>
                    </div>
                    <div className="grid grid-cols-2 gap-1.5 font-mono text-[11px]">
                      <div className="rounded border border-slate-800 bg-[#0f1520] px-2 py-1.5">
                        <span className="block text-[10px] text-slate-500">Commander Cast</span>
                        <span className="text-sky-300">
                          {formatSimRate(liveScenario.commander_cast_rate)}
                        </span>
                      </div>
                      <div className="rounded border border-slate-800 bg-[#0f1520] px-2 py-1.5">
                        <span className="block text-[10px] text-slate-500">Recast Rate</span>
                        <span className="text-emerald-300">
                          {formatSimRate(liveScenario.commander_recast_rate)}
                        </span>
                      </div>
                      <div className="rounded border border-slate-800 bg-[#0f1520] px-2 py-1.5">
                        <span className="block text-[10px] text-slate-500">Post-Wipe Mana T6</span>
                        <span className="text-slate-200">
                          {liveScenario.post_wipe_mana_t6 !== null
                            ? liveScenario.post_wipe_mana_t6.toFixed(2)
                            : "Unknown"}
                        </span>
                      </div>
                      <div className="rounded border border-slate-800 bg-[#0f1520] px-2 py-1.5">
                        <span className="block text-[10px] text-slate-500">Protection Saves</span>
                        <span className="text-amber-300">
                          {liveScenario.protection_saves.toLocaleString()}
                        </span>
                      </div>
                    </div>
                    {liveScenario.limitations.length > 0 && (
                      <ul className="space-y-1 text-[10px] text-slate-400">
                        {liveScenario.limitations.map((lim) => (
                          <li key={lim} className="flex items-start gap-1.5">
                            <span className="mt-1 h-1 w-1 shrink-0 rounded-full bg-amber-400" />
                            <span>{lim}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                ) : (
                  <div className="mt-3 border-t border-slate-800/80 pt-2.5">
                    <p className="font-mono text-[10px] uppercase tracking-wider text-slate-500">
                      Planned Metrics ({slot.backendHook})
                    </p>
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {slot.plannedMetrics.map((metric) => (
                        <span
                          key={metric}
                          className="inline-flex items-center gap-1 rounded border border-slate-800 bg-[#0f1520] px-2 py-0.5 text-[11px] text-slate-400"
                        >
                          <Layers className="h-2.5 w-2.5 text-slate-500" />
                          {metric}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
