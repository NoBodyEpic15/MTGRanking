import { Activity, AlertTriangle, Droplets, Gauge, Sparkles } from "lucide-react";
import {
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { MANA_COLOR_META } from "../lib/cards";
import type {
  ColorFixingMetric,
  ManaCurveBucket,
  PillarKey,
  PillarScore,
  SimulationReportPayload,
} from "../types/api";
import { METRIC_EXPLANATIONS, MetricExplainer } from "./MetricExplainer";

interface ChartsSectionProps {
  pillars: PillarScore[];
  manaCurve: ManaCurveBucket[];
  colorFixing: ColorFixingMetric[];
  untappedLandRatio: number;
  totalLands: number;
  simulation: SimulationReportPayload | null;
  simulationWarning?: string | null;
  onSelectPillar: (key: PillarKey) => void;
  onOpenSimulationExplorer?: () => void;
}

const SHORT_PILLAR_LABEL: Record<PillarKey, string> = {
  card_quality: "Quality",
  synergy: "Synergy",
  wincons_combos: "Wincons",
  effective_speed: "Speed",
  interaction_resilience: "Interaction",
  mana_base_consistency: "Mana Base",
};

interface GoldfishChartRow {
  turn: number;
  avg_mana: number;
  p25_mana: number | null;
  p75_mana: number | null;
  iqr_base: number;
  iqr_spread: number;
}

function formatRate(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "Unknown";
  }
  return `${(value * 100).toFixed(1)}%`;
}

function formatTurn(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "Unknown";
  }
  return `T${value.toFixed(2)}`;
}

function GoldfishTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: Array<{ payload?: GoldfishChartRow }>;
}) {
  if (!active || !payload || payload.length === 0) return null;
  const row = payload[0]?.payload;
  if (!row) return null;

  return (
    <div className="rounded-lg border border-slate-700 bg-[#0b1019] px-3 py-2 text-xs text-slate-100 shadow-lg">
      <p className="font-mono font-semibold text-white">Turn T{row.turn}</p>
      <div className="mt-1 space-y-0.5 font-mono text-[11px]">
        <p className="text-sky-300">
          P75 (Upper Quartile): {row.p75_mana !== null ? row.p75_mana.toFixed(1) : "Unknown"}
        </p>
        <p className="text-emerald-300">Mean Mana: {row.avg_mana.toFixed(2)}</p>
        <p className="text-slate-300">
          P25 (Lower Quartile): {row.p25_mana !== null ? row.p25_mana.toFixed(1) : "Unknown"}
        </p>
      </div>
    </div>
  );
}

export function ChartsSection({
  pillars,
  manaCurve,
  colorFixing,
  untappedLandRatio,
  totalLands,
  simulation,
  simulationWarning,
  onSelectPillar,
  onOpenSimulationExplorer,
}: ChartsSectionProps) {
  const radarData = pillars.map((p) => ({
    key: p.key,
    subject: SHORT_PILLAR_LABEL[p.key] ?? p.label,
    score: Number(p.score.toFixed(2)),
    fullMark: 10,
  }));

  const simTurns = simulation
    ? simulation.mana_by_turn.length > 0
      ? simulation.mana_by_turn
      : [
          { turn: 2, avg_mana: simulation.avg_mana_t2, p25_mana: null, p75_mana: null },
          { turn: 3, avg_mana: simulation.avg_mana_t3, p25_mana: null, p75_mana: null },
          { turn: 4, avg_mana: simulation.avg_mana_t4, p25_mana: null, p75_mana: null },
          { turn: 5, avg_mana: simulation.avg_mana_t5, p25_mana: null, p75_mana: null },
        ]
    : [];

  const goldfishRows: GoldfishChartRow[] = simTurns.map((point) => {
    const p25 = point.p25_mana;
    const p75 = point.p75_mana;
    const hasQuartileRange = p25 !== null && p75 !== null;
    return {
      turn: point.turn,
      avg_mana: Number(point.avg_mana.toFixed(2)),
      p25_mana: p25,
      p75_mana: p75,
      iqr_base: p25 ?? 0,
      iqr_spread: hasQuartileRange ? Math.max(0, p75 - p25) : 0,
    };
  });

  const horizon = simulation
    ? simulation.turns || simulation.mana_by_turn.length || 10
    : 10;

  const speedPillar = pillars.find((p) => p.key === "effective_speed");

  return (
    <section className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-2">
        {/* 6-Axis Pillar Radar */}
        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
          <div className="flex items-start justify-between gap-2">
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-amber-400">
                Six-Pillar Profile
              </p>
              <h3 className="mt-0.5 text-base font-semibold text-white">
                Evaluation Radar (0–10)
              </h3>
            </div>
            <span className="text-xs text-slate-400">Click any pillar to inspect math</span>
          </div>

          <div className="mt-2 h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart cx="50%" cy="50%" outerRadius="72%" data={radarData}>
                <PolarGrid stroke="#1e293b" />
                <PolarAngleAxis
                  dataKey="subject"
                  tick={{ fill: "#cbd5e1", fontSize: 12 }}
                />
                <PolarRadiusAxis
                  angle={30}
                  domain={[0, 10]}
                  tick={{ fill: "#64748b", fontSize: 10 }}
                  axisLine={false}
                />
                <Radar
                  name="Score"
                  dataKey="score"
                  stroke="#f59e0b"
                  strokeWidth={2}
                  fill="#f59e0b"
                  fillOpacity={0.22}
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
              </RadarChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-3">
            {pillars.map((pillar) => (
              <button
                key={pillar.key}
                type="button"
                onClick={() => onSelectPillar(pillar.key)}
                className="flex items-center justify-between rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2 text-left text-xs transition hover:border-amber-500/45"
              >
                <span className="truncate text-slate-300">
                  {SHORT_PILLAR_LABEL[pillar.key] ?? pillar.label}
                </span>
                <span className="font-mono font-semibold text-amber-300">
                  {pillar.score.toFixed(1)}
                </span>
              </button>
            ))}
          </div>
        </div>

        {/* Raw CMC vs Effective eCMC */}
        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
          <div className="flex items-start justify-between gap-2">
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-sky-400">
                Lens-Adjusted Curve
              </p>
              <h3 className="mt-0.5 text-base font-semibold text-white">
                Raw CMC vs. Effective CMC (eCMC)
              </h3>
            </div>
            <span className="text-xs text-slate-400">Nonland spells</span>
          </div>

          <div className="mt-2 h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={manaCurve}
                margin={{ top: 12, right: 12, left: -16, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                <XAxis
                  dataKey="cmc_label"
                  stroke="#94a3b8"
                  tick={{ fill: "#94a3b8", fontSize: 12 }}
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
                <Legend wrapperStyle={{ fontSize: "12px", color: "#cbd5e1" }} />
                <Bar
                  dataKey="raw_count"
                  name="Raw CMC"
                  fill="#38bdf8"
                  radius={[4, 4, 0, 0]}
                />
                <Bar
                  dataKey="effective_count"
                  name="Effective eCMC"
                  fill="#10b981"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <p className="mt-3 text-xs leading-relaxed text-slate-400">
            Cheating and cost-reduction lenses shift expensive targets down from high Raw CMC bars
            into lower Effective eCMC buckets, reflecting real game deployment turns.
          </p>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Hypergeometric Color Fixing */}
        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Droplets className="h-4 w-4 text-sky-400" />
              <div>
                <h3 className="text-base font-semibold text-white">
                  Hypergeometric Color Fixing &amp; Lands
                </h3>
                <p className="text-xs text-slate-400">
                  {totalLands} total lands · {(untappedLandRatio * 100).toFixed(0)}% enter untapped
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => onSelectPillar("mana_base_consistency")}
              className="rounded border border-slate-700 bg-[#0b1019] px-2.5 py-1 text-xs text-slate-300 hover:border-amber-500/40"
            >
              Inspect Mana Math
            </button>
          </div>

          {colorFixing.length === 0 ? (
            <div className="mt-4 rounded-lg border border-slate-800 bg-[#0b1019] p-4 text-xs text-slate-400">
              Colorless commander identity — colored source requirements do not apply.
            </div>
          ) : (
            <div className="mt-4 space-y-3">
              {colorFixing.map((metric) => {
                const colorMeta = MANA_COLOR_META[metric.color] ?? MANA_COLOR_META.C;
                const statusBadge =
                  metric.status === "healthy"
                    ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                    : metric.status === "tight"
                      ? "border-amber-500/40 bg-amber-500/10 text-amber-300"
                      : "border-rose-500/40 bg-rose-500/10 text-rose-300";

                const ratioPct = Math.min(
                  100,
                  metric.recommended_sources > 0
                    ? (metric.sources / metric.recommended_sources) * 100
                    : 100,
                );

                return (
                  <div
                    key={metric.color}
                    className="rounded-lg border border-slate-800 bg-[#0b1019] p-3"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                      <div className="flex items-center gap-2">
                        <span
                          className={`inline-flex h-5 w-5 items-center justify-center rounded-full border font-mono text-[10px] font-bold ${colorMeta.badgeClass}`}
                        >
                          {metric.color}
                        </span>
                        <span className="font-medium text-slate-100">{colorMeta.name}</span>
                        <span className="font-mono text-slate-400">
                          {metric.pip_count} pips
                        </span>
                      </div>

                      <div className="flex items-center gap-2">
                        <span className="font-mono text-slate-200">
                          {metric.sources} / {metric.recommended_sources} sources
                        </span>
                        <span
                          className={`rounded border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadge}`}
                        >
                          {metric.status}
                        </span>
                      </div>
                    </div>

                    <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                      <div
                        className="h-full rounded-full transition-all"
                        style={{
                          width: `${Math.max(4, ratioPct)}%`,
                          backgroundColor: colorMeta.barColor,
                        }}
                      />
                    </div>

                    <div className="mt-2 flex flex-wrap gap-4 font-mono text-[11px] text-slate-400">
                      <span>T3 single pip: {(metric.prob_1_by_turn_3 * 100).toFixed(1)}%</span>
                      <span>T4 double pip: {(metric.prob_2_by_turn_4 * 100).toFixed(1)}%</span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Goldfish Mana-per-Turn Quartile Chart */}
        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Gauge
                className={`h-4 w-4 ${simulation ? "text-emerald-400" : "text-amber-400"}`}
              />
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-base font-semibold text-white">
                    Goldfish Mana Curve &amp; Reach (Quartiles)
                  </h3>
                  <MetricExplainer
                    explanation={METRIC_EXPLANATIONS.goldfish_simulation}
                    align="left"
                  />
                </div>
                <p className="text-xs text-slate-400">
                  {simulation
                    ? `${simulation.iterations.toLocaleString()} unopposed role simulations · ${horizon} turns${
                        simulation.seed !== null ? ` · seed ${simulation.seed}` : ""
                      }`
                    : "Static analysis only — unopposed role simulation did not run"}
                </p>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`rounded border px-2 py-0.5 font-mono text-[10px] uppercase ${
                  simulation
                    ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                    : "border-amber-500/40 bg-amber-500/12 text-amber-300"
                }`}
              >
                {simulation ? "Unopposed Role Simulation · Static Score Kept" : "Static Analysis Only"}
              </span>
              {onOpenSimulationExplorer && (
                <button
                  type="button"
                  onClick={onOpenSimulationExplorer}
                  className="rounded border border-slate-700 bg-[#0b1019] px-2.5 py-1 text-xs font-medium text-emerald-300 transition hover:border-emerald-500/45"
                >
                  Open Simulation Explorer
                </button>
              )}
            </div>
          </div>

          {simulation ? (
            <div className="mt-3 space-y-3">
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart
                    data={goldfishRows}
                    margin={{ top: 10, right: 12, left: -16, bottom: 0 }}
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
                    <Tooltip content={<GoldfishTooltip />} />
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
                      dot={false}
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

              <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-3">
                <div className="rounded border border-slate-800 bg-[#0b1019] p-2.5">
                  <span className="text-slate-400">Simulations</span>
                  <p className="mt-0.5 font-mono font-semibold text-white">
                    {simulation.iterations.toLocaleString()} runs
                  </p>
                  <p className="font-mono text-[10px] text-slate-500">
                    {horizon}-turn goldfish window
                  </p>
                </div>

                <div className="rounded border border-slate-800 bg-[#0b1019] p-2.5">
                  <span className="text-slate-400">Commander Reached (T1–T{horizon})</span>
                  <p className="mt-0.5 font-mono font-semibold text-sky-300">
                    {simulation.commander_cast_rate === 0
                      ? "0.0% (0 hits)"
                      : formatRate(simulation.commander_cast_rate)}
                  </p>
                  <p className="font-mono text-[10px] text-slate-400">
                    {simulation.commander_cast_rate === 0
                      ? `No hits in T1–T${horizon} window`
                      : `Avg when reached: ${formatTurn(simulation.avg_commander_cast_turn)}`}
                  </p>
                </div>

                <div className="rounded border border-slate-800 bg-[#0b1019] p-2.5">
                  <span className="text-slate-400">Lens Payoff Reached (T1–T{horizon})</span>
                  {simulation.lens_payoff_rate === null ||
                  simulation.lens_payoff_rate === undefined ||
                  Number.isNaN(simulation.lens_payoff_rate) ? (
                    <>
                      <p className="mt-0.5 font-mono font-semibold text-slate-300">Unavailable</p>
                      <p className="font-mono text-[10px] text-slate-500">
                        No modeled payoff in deck
                      </p>
                    </>
                  ) : simulation.lens_payoff_rate === 0 ? (
                    <>
                      <p className="mt-0.5 font-mono font-semibold text-amber-300">0.0% (0 hits)</p>
                      <p className="font-mono text-[10px] text-slate-400">
                        No hits in T1–T{horizon} window
                      </p>
                    </>
                  ) : (
                    <>
                      <p className="mt-0.5 font-mono font-semibold text-amber-300">
                        {formatRate(simulation.lens_payoff_rate)}
                      </p>
                      <p className="font-mono text-[10px] text-slate-400">
                        Avg when reached: {formatTurn(simulation.avg_lens_payoff_turn)}
                      </p>
                    </>
                  )}
                </div>

                <div className="rounded border border-slate-800 bg-[#0b1019] p-2.5">
                  <span className="text-slate-400">Opening 7 Keepable</span>
                  <p className="mt-0.5 font-mono font-semibold text-emerald-300">
                    {formatRate(simulation.keepable_hand_rate)}
                  </p>
                  <p className="font-mono text-[10px] text-slate-500">2–4 lands in opening 7</p>
                </div>

                <div className="rounded border border-slate-800 bg-[#0b1019] p-2.5">
                  <span className="text-slate-400">Mana Screw / Flood</span>
                  <p className="mt-0.5 font-mono font-semibold text-rose-300">
                    {formatRate(simulation.mana_screw_rate)} /{" "}
                    {formatRate(simulation.mana_flood_rate)}
                  </p>
                  <p className="font-mono text-[10px] text-slate-500">&lt;3 / 7+ lands by T5</p>
                </div>

                <div className="rounded border border-slate-800 bg-[#0b1019] p-2.5">
                  <span className="text-slate-400">Unmeasured in v1</span>
                  <p className="mt-0.5 font-mono text-[11px] font-semibold text-slate-200">
                    Combo: {formatTurn(simulation.avg_combo_assembly_turn)}
                  </p>
                  <p className="font-mono text-[10px] text-slate-400">
                    T3 color hit: {formatRate(simulation.color_hit_rate_t3)}
                  </p>
                </div>
              </div>

              <p className="text-[11px] leading-relaxed text-slate-500">
                Unopposed goldfish mana and play-pattern telemetry displayed alongside the static
                reference score — does not model opponents, interaction, or game outcomes.
              </p>
            </div>
          ) : (
            <div className="mt-4 space-y-3 rounded-lg border border-amber-500/35 bg-[#0b1019] p-4">
              <div className="flex items-start gap-3">
                <AlertTriangle className="mt-0.5 h-4.5 w-4.5 shrink-0 text-amber-400" />
                <div>
                  <p className="text-sm font-semibold text-amber-200">
                    Static Analysis Only — Goldfish Metrics Unknown
                  </p>
                  <p className="mt-1 text-xs leading-relaxed text-slate-300">
                    {simulationWarning ??
                      "Goldfish simulation requires a complete, resolved 100-card deck with 1 or 2 commanders."}
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2 text-xs">
                <div className="rounded border border-slate-800 bg-[#0f1520] p-2.5">
                  <span className="text-slate-400">Simulations</span>
                  <p className="mt-0.5 font-mono font-semibold text-slate-300">Unknown</p>
                </div>
                <div className="rounded border border-slate-800 bg-[#0f1520] p-2.5">
                  <span className="text-slate-400">Commander Reach</span>
                  <p className="mt-0.5 font-mono font-semibold text-slate-300">Unknown</p>
                </div>
                <div className="rounded border border-slate-800 bg-[#0f1520] p-2.5">
                  <span className="text-slate-400">Payoff Reach</span>
                  <p className="mt-0.5 font-mono font-semibold text-slate-300">Unknown</p>
                </div>
              </div>

              <div className="flex items-start gap-3 border-t border-slate-800 pt-3">
                <Activity className="mt-0.5 h-4 w-4 shrink-0 text-sky-400" />
                <div className="min-w-0 flex-1 text-xs">
                  <p className="font-semibold text-slate-200">
                    Static Speed Active ({speedPillar ? `${speedPillar.score.toFixed(1)} / 10` : "Unknown"})
                  </p>
                  {speedPillar && (
                    <div className="mt-1 flex items-center justify-between gap-2 text-slate-400">
                      <span className="inline-flex items-center gap-1.5">
                        <Sparkles className="h-3.5 w-3.5 shrink-0 text-amber-400" />
                        {speedPillar.summary}
                      </span>
                      <button
                        type="button"
                        onClick={() => onSelectPillar("effective_speed")}
                        className="shrink-0 font-medium text-amber-300 hover:underline"
                      >
                        Formula
                      </button>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
