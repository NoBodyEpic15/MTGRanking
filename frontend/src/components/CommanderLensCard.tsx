import {
  ChevronDown,
  ChevronRight,
  Cpu,
  Layers,
  SlidersHorizontal,
  Sparkles,
} from "lucide-react";
import { useState } from "react";

import { type IntelligenceStrategy, formatArchetypeLabel } from "../lib/intelligence";
import type { ActiveLens } from "../types/api";

interface CommanderLensCardProps {
  lenses: ActiveLens[];
  rawAvgCmc: number;
  effectiveAvgCmc: number;
  commanderThemes?: IntelligenceStrategy[];
  onOpenSynergyExplorer?: () => void;
  onOpenDetectedThemes?: () => void;
}

export function CommanderLensCard({
  lenses,
  rawAvgCmc,
  effectiveAvgCmc,
  commanderThemes = [],
  onOpenSynergyExplorer,
  onOpenDetectedThemes,
}: CommanderLensCardProps) {
  const [expandedLenses, setExpandedLenses] = useState<Record<string, boolean>>({});
  const cmcDelta = rawAvgCmc - effectiveAvgCmc;

  function toggleLens(lensType: string) {
    setExpandedLenses((prev) => ({ ...prev, [lensType]: !prev[lensType] }));
  }

  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5 sm:p-6">
      <div className="flex flex-col gap-3 border-b border-slate-800/80 pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-amber-500/30 bg-amber-500/10 text-amber-300">
            <Cpu className="h-4.5 w-4.5" />
          </div>
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-amber-400">
              Commander Gameplan
            </p>
            <h3 className="text-base font-semibold text-white">
              Strategy &amp; Curve Adjustments
            </h3>
          </div>
        </div>

        <div className="flex items-center gap-3 rounded-lg border border-slate-800 bg-[#0b1019] px-3.5 py-2 text-xs">
          <div>
            <span className="text-slate-400">Raw Avg CMC: </span>
            <span className="font-mono font-semibold text-slate-200">{rawAvgCmc.toFixed(2)}</span>
          </div>
          <span className="text-slate-600">-&gt;</span>
          <div>
            <span className="text-slate-400">Effective eCMC: </span>
            <span className="font-mono font-semibold text-emerald-300">
              {effectiveAvgCmc.toFixed(2)}
            </span>
          </div>
          {Math.abs(cmcDelta) >= 0.05 && (
            <span className="rounded border border-emerald-500/35 bg-emerald-500/10 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-emerald-300">
              {cmcDelta > 0 ? `-${cmcDelta.toFixed(2)} curve` : `+${Math.abs(cmcDelta).toFixed(2)}`}
            </span>
          )}
        </div>
      </div>

      {lenses.length === 0 ? (
        <div className="mt-4 flex items-start gap-3 rounded-lg border border-slate-800 bg-[#0b1019] p-4 text-sm text-slate-300">
          <Layers className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
          <p className="text-xs leading-relaxed text-slate-400 sm:text-sm">
            No special cost-cheat, graveyard, tax, or value adjustment applied for this commander.
            Standard Commander mana-curve, card draw, and synergy baselines apply.
          </p>
        </div>
      ) : (
        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          {lenses.map((lens) => {
            const isExpanded = Boolean(expandedLenses[lens.lens_type]);
            return (
              <article
                key={lens.lens_type}
                className="flex flex-col justify-between rounded-lg border border-slate-800 bg-[#0b1019] p-4"
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded border border-amber-500/35 bg-amber-500/12 px-2 py-0.5 text-sm font-semibold text-amber-200">
                        {lens.display_name}
                      </span>
                    </div>
                    <span className="font-mono text-[11px] text-slate-400">
                      {lens.source.replace("_", " ")} · {(lens.confidence * 100).toFixed(0)}% conf
                    </span>
                  </div>

                  {lens.commanders_matched.length > 0 && (
                    <p className="mt-1.5 text-xs text-slate-400">
                      Triggered by:{" "}
                      <span className="font-medium text-slate-200">
                        {lens.commanders_matched.join(", ")}
                      </span>
                    </p>
                  )}

                  <ul className="mt-3 space-y-1 text-xs leading-relaxed text-slate-300">
                    {lens.activation_reasons.map((reason, idx) => (
                      <li key={idx} className="flex items-start gap-2">
                        <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-amber-400" />
                        <span>{reason}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="mt-4 border-t border-slate-800/80 pt-3">
                  <button
                    type="button"
                    onClick={() => toggleLens(lens.lens_type)}
                    aria-expanded={isExpanded}
                    className="flex w-full items-center justify-between gap-2 text-left text-xs text-slate-300 transition hover:text-white"
                  >
                    <span className="inline-flex items-center gap-1.5 font-medium">
                      <SlidersHorizontal className="h-3.5 w-3.5 text-sky-400" />
                      Scoring adjustments ({lens.rule_modifiers.length})
                    </span>
                    {isExpanded ? (
                      <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
                    ) : (
                      <ChevronRight className="h-3.5 w-3.5 text-slate-400" />
                    )}
                  </button>

                  {isExpanded && (
                    <div className="mt-2.5 space-y-2">
                      <div className="flex items-center justify-between text-[10px]">
                        <span className="rounded border border-slate-700 bg-slate-900 px-1.5 py-0.5 font-mono text-slate-400">
                          Lens ID: {lens.lens_type}
                        </span>
                      </div>
                      {lens.rule_modifiers.map((mod) => (
                        <div
                          key={mod.rule}
                          className="rounded border border-slate-800/80 bg-[#0f1520] px-2.5 py-2 text-xs"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-mono text-[11px] font-medium text-sky-300">
                              {mod.rule}
                            </span>
                            <span className="font-mono text-[10px] text-emerald-300">
                              {mod.impact}
                            </span>
                          </div>
                          <p className="mt-0.5 text-[11px] text-slate-400">{mod.description}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      )}

      {commanderThemes.length > 0 && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-800/80 bg-[#0b1019] px-4 py-3 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 font-medium text-sky-300">
              <Sparkles className="h-3.5 w-3.5" />
              Detected Commander Themes:
            </span>
            {commanderThemes.map((theme) => (
              <span
                key={theme.archetype}
                className="rounded border border-sky-500/35 bg-sky-500/10 px-2 py-0.5 text-[11px] text-sky-200"
              >
                {formatArchetypeLabel(theme.archetype)} ({theme.direct_support.length})
              </span>
            ))}
          </div>

          {(onOpenSynergyExplorer || onOpenDetectedThemes) && (
            <button
              type="button"
              onClick={onOpenSynergyExplorer ?? onOpenDetectedThemes}
              className="font-medium text-amber-300 transition hover:text-amber-200 hover:underline"
            >
              Explore Combos &amp; Synergy -&gt;
            </button>
          )}
        </div>
      )}
    </section>
  );
}
