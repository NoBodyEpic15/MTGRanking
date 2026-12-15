import { Activity, Droplets, Gauge, Sparkles } from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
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

interface ChartsSectionProps {
  pillars: PillarScore[];
  manaCurve: ManaCurveBucket[];
  colorFixing: ColorFixingMetric[];
  untappedLandRatio: number;
  totalLands: number;
  simulation: SimulationReportPayload | null;
  onSelectPillar: (key: PillarKey) => void;
}

const SHORT_PILLAR_LABEL: Record<PillarKey, string> = {
  card_quality: "Quality",
  synergy: "Synergy",
  wincons_combos: "Wincons",
  effective_speed: "Speed",
  interaction_resilience: "Interaction",
  mana_base_consistency: "Mana Base",
};

export function ChartsSection({
  pillars,
  manaCurve,
  colorFixing,
  untappedLandRatio,
  totalLands,
  simulation,
  onSelectPillar,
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

        {/* Goldfish Mana-per-Turn Chart (Track B ready) */}
        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Gauge className="h-4 w-4 text-emerald-400" />
              <div>
                <h3 className="text-base font-semibold text-white">
                  Goldfish Mana-per-Turn Velocity
                </h3>
                <p className="text-xs text-slate-400">
                  {simulation
                    ? `${simulation.iterations.toLocaleString()} NumPy Monte Carlo iterations`
                    : "Awaiting Track B GoldfishSimulator attachment"}
                </p>
              </div>
            </div>
            <span
              className={`rounded border px-2 py-0.5 font-mono text-[10px] uppercase ${
                simulation
                  ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                  : "border-slate-700 bg-slate-800/80 text-slate-300"
              }`}
            >
              {simulation ? "Live Simulation" : "Track B Hook Ready"}
            </span>
          </div>

          {simulation ? (
            <div className="mt-3 space-y-3">
              <div className="h-52 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart
                    data={simTurns}
                    margin={{ top: 10, right: 12, left: -16, bottom: 0 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                    <XAxis
                      dataKey="turn"
                      stroke="#94a3b8"
                      tickFormatter={(v) => `T${v}`}
                      tick={{ fill: "#94a3b8", fontSize: 12 }}
                    />
                    <YAxis stroke="#94a3b8" tick={{ fill: "#64748b", fontSize: 11 }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0b1019",
                        borderColor: "#334155",
                        borderRadius: "8px",
                        color: "#f8fafc",
                        fontSize: "12px",
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="avg_mana"
                      name="Avg Available Mana"
                      stroke="#10b981"
                      fill="#10b981"
                      fillOpacity={0.2}
                      strokeWidth={2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
                <div className="rounded border border-slate-800 bg-[#0b1019] p-2">
                  <span className="text-slate-400">Keepable Hand</span>
                  <p className="font-mono font-semibold text-emerald-300">
                    {(simulation.keepable_hand_rate * 100).toFixed(0)}%
                  </p>
                </div>
                <div className="rounded border border-slate-800 bg-[#0b1019] p-2">
                  <span className="text-slate-400">Commander Turn</span>
                  <p className="font-mono font-semibold text-white">
                    {simulation.avg_commander_cast_turn
                      ? `T${simulation.avg_commander_cast_turn.toFixed(1)}`
                      : "N/A"}
                  </p>
                </div>
                <div className="rounded border border-slate-800 bg-[#0b1019] p-2">
                  <span className="text-slate-400">Lens Payoff Turn</span>
                  <p className="font-mono font-semibold text-amber-300">
                    {simulation.avg_lens_payoff_turn
                      ? `T${simulation.avg_lens_payoff_turn.toFixed(1)}`
                      : "N/A"}
                  </p>
                </div>
                <div className="rounded border border-slate-800 bg-[#0b1019] p-2">
                  <span className="text-slate-400">Mana Screw</span>
                  <p className="font-mono font-semibold text-rose-300">
                    {(simulation.mana_screw_rate * 100).toFixed(0)}%
                  </p>
                </div>
              </div>
            </div>
          ) : (
            <div className="mt-4 flex flex-col justify-between rounded-lg border border-dashed border-slate-700/90 bg-[#0b1019] p-5">
              <div className="flex items-start gap-3">
                <Activity className="mt-0.5 h-5 w-5 shrink-0 text-amber-400" />
                <div>
                  <p className="text-sm font-semibold text-slate-200">
                    Static Speed Active ({speedPillar ? `${speedPillar.score.toFixed(1)} / 10` : "—"})
                  </p>
                  <p className="mt-1 text-xs leading-relaxed text-slate-400">
                    Currently scoring velocity analytically from fast mana density, ramp spells,
                    and lens-adjusted Effective CMC. Once Track B (`GoldfishSimulator`) plugs into
                    the `simulation` response field, this panel automatically renders T2–T5 mana
                    percentiles, mulligan keep rates, and commander cast turns.
                  </p>
                </div>
              </div>
              {speedPillar && (
                <div className="mt-4 flex items-center justify-between border-t border-slate-800 pt-3 text-xs">
                  <span className="inline-flex items-center gap-1.5 text-slate-400">
                    <Sparkles className="h-3.5 w-3.5 text-amber-400" />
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
          )}
        </div>
      </div>
    </section>
  );
}
