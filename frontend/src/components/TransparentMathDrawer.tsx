import { Calculator, Cpu, X } from "lucide-react";
import { useEffect } from "react";

import type { CardScoreBreakdown, PillarKey, PillarScore } from "../types/api";
import { METRIC_EXPLANATIONS, MetricExplainer } from "./MetricExplainer";

interface TransparentMathDrawerProps {
  open: boolean;
  pillars: PillarScore[];
  powerRating: number;
  selectedPillarKey: PillarKey;
  cardBreakdowns: CardScoreBreakdown[];
  onSelectPillar: (key: PillarKey) => void;
  onInspectCard?: (cardName: string) => void;
  onClose: () => void;
}

export function TransparentMathDrawer({
  open,
  pillars,
  powerRating,
  selectedPillarKey,
  cardBreakdowns,
  onSelectPillar,
  onInspectCard,
  onClose,
}: TransparentMathDrawerProps) {
  useEffect(() => {
    if (!open) return;
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        onClose();
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const activePillar =
    pillars.find((p) => p.key === selectedPillarKey) ?? pillars[0] ?? null;

  const weightedSum = pillars.reduce((sum, p) => sum + p.score * p.weight, 0);
  const weightsReconcile =
    pillars.length > 0 && Math.abs(weightedSum - powerRating) <= 0.05;

  const relevantCards = [...cardBreakdowns]
    .sort((a, b) => {
      if (selectedPillarKey === "synergy") {
        return Math.abs(b.synergy_delta) - Math.abs(a.synergy_delta);
      }
      return b.quality_score - a.quality_score;
    })
    .slice(0, 10);

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-xs"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Transparent Math Drawer"
        onClick={(e) => e.stopPropagation()}
        className="flex h-full w-full max-w-xl flex-col border-l border-slate-800 bg-[#0b1019] text-slate-100 shadow-2xl"
      >
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <Calculator className="h-4.5 w-4.5 text-amber-400" />
            <div>
              <h3 className="text-base font-semibold text-white">How Your Score Is Calculated</h3>
              <p className="text-xs text-slate-400">
                Exact category weights, formulas, and top card contributors behind your Power Rating
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close math drawer"
            className="rounded-lg border border-slate-800 p-1.5 text-slate-400 transition hover:border-slate-700 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="border-b border-slate-800 bg-[#080c12] px-5 py-3">
          <div className="flex flex-wrap gap-1.5">
            {pillars.map((pillar) => {
              const selected = activePillar?.key === pillar.key;
              return (
                <button
                  key={pillar.key}
                  type="button"
                  onClick={() => onSelectPillar(pillar.key)}
                  className={`rounded-md border px-2.5 py-1 text-xs font-medium transition ${
                    selected
                      ? "border-amber-500/45 bg-amber-500/15 text-amber-300"
                      : "border-slate-800 bg-[#0f1520] text-slate-400 hover:text-slate-200"
                  }`}
                >
                  {pillar.label}{" "}
                  <span className="font-mono text-[11px] opacity-85">
                    {pillar.score.toFixed(1)}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-5">
          {activePillar ? (
            <>
              <div className="rounded-lg border border-slate-800 bg-[#0f1520] p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="font-mono text-[11px] uppercase tracking-wider text-slate-400">
                        {weightsReconcile
                          ? `Pillar Rating (${(activePillar.weight * 100).toFixed(0)}% Power Weight)`
                          : "Pillar Rating (Weights under calibration)"}
                      </p>
                      <MetricExplainer
                        explanation={METRIC_EXPLANATIONS[activePillar.key]}
                        align="left"
                      />
                    </div>
                    <h4 className="mt-1 text-lg font-semibold text-white">
                      {activePillar.label}
                    </h4>
                  </div>
                  <div className="text-right">
                    <span className="font-mono text-2xl font-bold text-amber-300">
                      {activePillar.score.toFixed(2)}
                    </span>
                    <span className="font-mono text-xs text-slate-500"> / 10.0</span>
                  </div>
                </div>

                {!weightsReconcile && (
                  <p className="mt-2 text-[11px] text-amber-300/90">
                    Per-pillar weight percentages are hidden while overall power formula calibration
                    is in progress.
                  </p>
                )}

                <p className="mt-2 text-xs leading-relaxed text-slate-300 sm:text-sm">
                  {activePillar.summary}
                </p>

                <div className="mt-3 rounded border border-slate-800 bg-[#080c12] px-3 py-2">
                  <div className="mb-1 flex items-center justify-between text-[10px] font-mono uppercase tracking-wider text-slate-500">
                    <span>Formula</span>
                    <span className="inline-flex items-center gap-1 text-sky-400">
                      <Cpu className="h-3 w-3" />
                      {activePillar.used_simulation ? "Goldfish Simulation" : "Static Analytical"}
                    </span>
                  </div>
                  <code className="block font-mono text-xs leading-relaxed text-sky-300">
                    {activePillar.formula}
                  </code>
                </div>
              </div>

              <div>
                <h5 className="mb-2.5 font-mono text-xs uppercase tracking-wider text-slate-400">
                  Key Contributors ({activePillar.contributors.length})
                </h5>
                {activePillar.contributors.length === 0 ? (
                  <p className="rounded-lg border border-slate-800 bg-[#0f1520] p-3 text-xs text-slate-400">
                    No individual card outliers recorded for this pillar; computed from deck totals.
                  </p>
                ) : (
                  <div className="space-y-2">
                    {activePillar.contributors.map((item, idx) => (
                      <div
                        key={`${item.name}-${idx}`}
                        className="flex items-start justify-between gap-3 rounded-lg border border-slate-800 bg-[#0f1520] px-3.5 py-2.5 text-xs"
                      >
                        <div className="min-w-0">
                          <p className="font-semibold text-slate-100">{item.name}</p>
                          <p className="mt-0.5 text-slate-400">{item.reason}</p>
                        </div>
                        <span
                          className={`shrink-0 rounded border px-2 py-0.5 font-mono text-[11px] font-semibold ${
                            item.impact >= 0
                              ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                              : "border-rose-500/35 bg-rose-500/10 text-rose-300"
                          }`}
                        >
                          {item.impact >= 0 ? `+${item.impact.toFixed(2)}` : item.impact.toFixed(2)}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div>
                <div className="mb-2.5 flex items-center justify-between gap-2">
                  <h5 className="font-mono text-xs uppercase tracking-wider text-slate-400">
                    Top Evaluated Cards (Card-Level Quality &amp; eCMC)
                  </h5>
                  {onInspectCard && (
                    <span className="text-[11px] text-slate-500">Click row to inspect card</span>
                  )}
                </div>
                <div className="overflow-hidden rounded-lg border border-slate-800 bg-[#0f1520]">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 bg-[#080c12] font-mono text-[10px] uppercase text-slate-400">
                      <tr>
                        <th className="px-3 py-2">Card</th>
                        <th className="px-2 py-2">CMC -&gt; eCMC</th>
                        <th className="px-2 py-2 text-right">Quality</th>
                        <th className="px-3 py-2 text-right">Synergy</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {relevantCards.map((card) => (
                        <tr
                          key={`${card.section}-${card.name}`}
                          onClick={() => onInspectCard?.(card.name)}
                          className={`hover:bg-slate-800/40 ${
                            onInspectCard ? "cursor-pointer" : ""
                          }`}
                        >
                          <td className="px-3 py-2">
                            <p className="font-medium text-slate-100">{card.name}</p>
                            <p className="text-[10px] text-slate-400">
                              {card.lens_role !== "neutral"
                                ? card.lens_role
                                : card.roles.join(", ") || "utility"}
                            </p>
                          </td>
                          <td className="px-2 py-2 font-mono text-[11px] text-slate-300">
                            {card.raw_cmc.toFixed(0)} -&gt;{" "}
                            <span
                              className={
                                card.effective_cmc < card.raw_cmc ? "text-emerald-300" : ""
                              }
                            >
                              {card.effective_cmc.toFixed(1)}
                            </span>
                          </td>
                          <td className="px-2 py-2 text-right font-mono text-sky-300">
                            {card.quality_score.toFixed(1)}
                          </td>
                          <td
                            className={`px-3 py-2 text-right font-mono ${
                              card.synergy_delta > 0
                                ? "text-emerald-300"
                                : card.synergy_delta < 0
                                  ? "text-rose-300"
                                  : "text-slate-500"
                            }`}
                          >
                            {card.synergy_delta > 0
                              ? `+${card.synergy_delta.toFixed(1)}`
                              : card.synergy_delta.toFixed(1)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          ) : (
            <p className="text-sm text-slate-400">No pillar metrics loaded yet.</p>
          )}
        </div>
      </div>
    </div>
  );
}
