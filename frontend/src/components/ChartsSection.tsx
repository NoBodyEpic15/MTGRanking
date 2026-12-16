import { Droplets } from "lucide-react";
import {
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
} from "../types/api";
import { METRIC_EXPLANATIONS, MetricExplainer } from "./MetricExplainer";

export const SHORT_PILLAR_LABEL: Record<PillarKey, string> = {
  card_quality: "Card Quality",
  synergy: "Synergy",
  wincons_combos: "Wincons",
  effective_speed: "Speed",
  interaction_resilience: "Interaction",
  mana_base_consistency: "Mana & Draw",
};

const TOOLTIP_STYLE = {
  backgroundColor: "#0b1019",
  borderColor: "#334155",
  borderRadius: "8px",
  color: "#f8fafc",
  fontSize: "12px",
};

interface DeckBreakdownRadarCardProps {
  pillars: PillarScore[];
  onSelectPillar: (key: PillarKey) => void;
}

export function DeckBreakdownRadarCard({ pillars, onSelectPillar }: DeckBreakdownRadarCardProps) {
  const radarData = pillars.map((p) => ({
    key: p.key,
    subject: SHORT_PILLAR_LABEL[p.key] ?? p.label,
    score: Number(p.score.toFixed(2)),
    fullMark: 10,
  }));

  return (
    <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-amber-400">
            Deck Breakdown
          </p>
          <h3 className="mt-0.5 text-base font-semibold text-white">6-Area Score Profile (0–10)</h3>
        </div>
        <span className="text-xs text-slate-400">Click any category to see how it's scored</span>
      </div>

      <div className="mt-2 h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <RadarChart cx="50%" cy="50%" outerRadius="58%" data={radarData}>
            <PolarGrid stroke="#1e293b" />
            <PolarAngleAxis dataKey="subject" tick={{ fill: "#cbd5e1", fontSize: 11 }} />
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
            <Tooltip contentStyle={TOOLTIP_STYLE} />
          </RadarChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-3">
        {pillars.map((pillar) => (
          <button
            key={pillar.key}
            type="button"
            onClick={() => onSelectPillar(pillar.key)}
            className="flex items-center justify-between gap-2 rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2 text-left text-xs transition hover:border-amber-500/45"
          >
            <span className="truncate text-slate-300">
              {SHORT_PILLAR_LABEL[pillar.key] ?? pillar.label}
            </span>
            <span className="font-mono font-semibold text-amber-300">{pillar.score.toFixed(1)}</span>
          </button>
        ))}
      </div>
    </div>
  );
}

interface ManaCurveAndFixingSectionProps {
  manaCurve: ManaCurveBucket[];
  colorFixing: ColorFixingMetric[];
  untappedLandRatio: number;
  totalLands: number;
  rampCount: number;
  fastManaCount: number;
  drawCount: number;
  rawAvgCmc: number | null;
  effectiveAvgCmc: number | null;
  onSelectPillar: (key: PillarKey) => void;
}

function StatTile({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3" title={hint}>
      <p className="text-[11px] text-slate-400">{label}</p>
      <p className="mt-0.5 font-mono text-lg font-semibold text-white">{value}</p>
      {hint && <p className="text-[10px] text-slate-500">{hint}</p>}
    </div>
  );
}

export function ManaCurveAndFixingSection({
  manaCurve,
  colorFixing,
  untappedLandRatio,
  totalLands,
  rampCount,
  fastManaCount,
  drawCount,
  rawAvgCmc,
  effectiveAvgCmc,
  onSelectPillar,
}: ManaCurveAndFixingSectionProps) {
  const curveValue =
    rawAvgCmc !== null && effectiveAvgCmc !== null
      ? `${rawAvgCmc.toFixed(2)} → ${effectiveAvgCmc.toFixed(2)}`
      : rawAvgCmc !== null
        ? rawAvgCmc.toFixed(2)
        : "Unknown";

  return (
    <section className="space-y-4">
      <div className="grid grid-cols-2 gap-2 lg:grid-cols-4">
        <StatTile
          label="Lands"
          value={String(totalLands)}
          hint={`${(untappedLandRatio * 100).toFixed(0)}% enter untapped`}
        />
        <StatTile
          label="Ramp Pieces"
          value={String(rampCount)}
          hint={`${fastManaCount} fast mana`}
        />
        <StatTile label="Card Draw Sources" value={String(drawCount)} />
        <StatTile label="Avg CMC → Effective eCMC" value={curveValue} hint="Nonland spells" />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-sky-400">
                Mana Curve
              </p>
              <h3 className="mt-0.5 text-base font-semibold text-white">
                Raw CMC vs. Effective CMC (eCMC)
              </h3>
            </div>
            <span className="text-xs text-slate-400">Nonland spells</span>
          </div>

          <div className="mt-2 h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={manaCurve} margin={{ top: 12, right: 12, left: -16, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                <XAxis dataKey="cmc_label" stroke="#94a3b8" tick={{ fill: "#94a3b8", fontSize: 12 }} />
                <YAxis allowDecimals={false} stroke="#94a3b8" tick={{ fill: "#64748b", fontSize: 11 }} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: "12px", color: "#cbd5e1" }} />
                <Bar dataKey="raw_count" name="Raw CMC" fill="#38bdf8" radius={[4, 4, 0, 0]} />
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
            Effective eCMC shows when a card usually hits the table. Cost reducers and "cheat into
            play" effects from your commander move expensive cards into lower buckets.
          </p>
        </div>

        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Droplets className="h-4 w-4 text-sky-400" />
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-base font-semibold text-white">
                    Color Fixing (Hitting Your Colors on Curve)
                  </h3>
                  <MetricExplainer
                    explanation={METRIC_EXPLANATIONS.mana_base_consistency}
                    align="left"
                  />
                </div>
                <p className="text-xs text-slate-400">
                  Chance to have the right colored sources by turn 3 and 4
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => onSelectPillar("mana_base_consistency")}
              className="rounded border border-slate-700 bg-[#0b1019] px-2.5 py-1 text-xs text-slate-300 hover:border-amber-500/40"
            >
              Mana Math
            </button>
          </div>

          {colorFixing.length === 0 ? (
            <div className="mt-4 rounded-lg border border-slate-800 bg-[#0b1019] p-4 text-xs text-slate-400">
              Colorless commander — no colored sources needed.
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
                  <div key={metric.color} className="rounded-lg border border-slate-800 bg-[#0b1019] p-3">
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                      <div className="flex items-center gap-2">
                        <span
                          className={`inline-flex h-5 w-5 items-center justify-center rounded-full border font-mono text-[10px] font-bold ${colorMeta.badgeClass}`}
                        >
                          {metric.color}
                        </span>
                        <span className="font-medium text-slate-100">{colorMeta.name}</span>
                        <span className="font-mono text-slate-400">{metric.pip_count} pips</span>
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
                        style={{ width: `${Math.max(4, ratioPct)}%`, backgroundColor: colorMeta.barColor }}
                      />
                    </div>

                    <div className="mt-2 flex flex-wrap gap-4 font-mono text-[11px] text-slate-400">
                      <span>Turn 3 (1+ source): {(metric.prob_1_by_turn_3 * 100).toFixed(1)}%</span>
                      <span>Turn 4 (2+ sources): {(metric.prob_2_by_turn_4 * 100).toFixed(1)}%</span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
