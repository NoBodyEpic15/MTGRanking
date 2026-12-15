import {
  AlertTriangle,
  ArrowRight,
  ChevronDown,
  ChevronRight,
  Crown,
  FlaskConical,
  GitFork,
  Info,
} from "lucide-react";
import { useState } from "react";

import {
  type IntelligenceLink,
  type IntelligenceStrategy,
  formatArchetypeLabel,
  formatChannelLabel,
  getChannelArchetype,
  getLinkEvidence,
  splitStrategies,
} from "../lib/intelligence";
import type { DeckIntelligence } from "../types/api";
import { METRIC_EXPLANATIONS, MetricExplainer } from "./MetricExplainer";

interface StrategyIntelligenceCardProps {
  intelligence?: DeckIntelligence | null;
  onInspectCard?: (cardName: string) => void;
  onOpenSynergyExplorer?: (cardName?: string) => void;
}

interface StrategyPanelProps {
  intelligence: DeckIntelligence;
  strategy: IntelligenceStrategy;
  variant: "commander" | "secondary";
  onInspectCard?: (cardName: string) => void;
}

function StrategyPanel({
  intelligence,
  strategy,
  variant,
  onInspectCard,
}: StrategyPanelProps) {
  const [expanded, setExpanded] = useState(false);
  const [expandedLinkKey, setExpandedLinkKey] = useState<string | null>(null);

  const directSet = new Set(strategy.direct_support.map((n) => n.toLowerCase()));
  const extraSupport = strategy.support.filter((n) => !directSet.has(n.toLowerCase()));

  const matchingLinks = intelligence.links.filter(
    (link) => getChannelArchetype(link.channel) === strategy.archetype,
  );
  const truncatedDeckWide = intelligence.total_links > intelligence.links.length;

  return (
    <article
      className={`rounded-lg border p-4 ${
        variant === "commander"
          ? "border-amber-500/35 bg-[#0b1019]"
          : "border-slate-800 bg-[#0b1019]"
      }`}
    >
      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 font-mono text-[10px] font-semibold uppercase ${
                variant === "commander"
                  ? "border-amber-500/40 bg-amber-500/12 text-amber-300"
                  : "border-slate-700 bg-slate-800 text-slate-300"
              }`}
            >
              {variant === "commander" && <Crown className="h-3 w-3" />}
              {variant === "commander" ? "Commander Theme" : "Secondary Candidate"}
            </span>
            <h4 className="text-sm font-semibold text-white">
              {formatArchetypeLabel(strategy.archetype)}
            </h4>
          </div>

          {strategy.commanders.length > 0 && (
            <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-xs text-slate-400">
              <span>Anchored by:</span>
              {strategy.commanders.map((cmdName) => (
                <button
                  key={cmdName}
                  type="button"
                  onClick={() => onInspectCard?.(cmdName)}
                  className="rounded border border-amber-500/35 bg-amber-500/10 px-1.5 py-0.5 text-[11px] font-medium text-amber-200 hover:border-amber-400"
                >
                  {cmdName}
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-1.5 font-mono text-[11px]">
          <span className="rounded border border-sky-500/35 bg-sky-500/10 px-2 py-0.5 text-sky-300">
            {strategy.direct_support.length} direct support
          </span>
          <span className="rounded border border-slate-700 bg-slate-800/80 px-2 py-0.5 text-slate-300">
            {strategy.support.length} support ·{" "}
            {strategy.untruncated_edge_count ?? strategy.edge_count} links
            {strategy.truncated_link_count && strategy.truncated_link_count > 0
              ? ` (${strategy.truncated_link_count} truncated)`
              : ""}
          </span>
        </div>
      </div>

      <div className="mt-3 flex items-center justify-between gap-2 border-t border-slate-800/80 pt-2.5 text-xs">
        <span className="text-slate-400">
          {strategy.recipients.length} payoff / demand card
          {strategy.recipients.length === 1 ? "" : "s"} connected
        </span>
        <button
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          aria-expanded={expanded}
          className="inline-flex items-center gap-1 font-medium text-sky-300 hover:text-sky-200"
        >
          {expanded ? (
            <>
              <ChevronDown className="h-3.5 w-3.5" />
              Hide Evidence &amp; Links
            </>
          ) : (
            <>
              <ChevronRight className="h-3.5 w-3.5" />
              Inspect Cards &amp; Oracle Evidence
            </>
          )}
        </button>
      </div>

      {expanded && (
        <div className="mt-3 space-y-3 border-t border-slate-800/70 pt-3 text-xs">
          <div className="grid gap-3 md:grid-cols-2">
            <div>
              <p className="mb-1.5 font-mono text-[10px] uppercase tracking-wider text-sky-400">
                Direct Support ({strategy.direct_support.length})
              </p>
              {strategy.direct_support.length === 0 ? (
                <p className="text-slate-500">None directly linked to a commander.</p>
              ) : (
                <div className="flex flex-wrap gap-1.5">
                  {strategy.direct_support.map((name) => (
                    <button
                      key={name}
                      type="button"
                      onClick={() => onInspectCard?.(name)}
                      className="rounded border border-sky-500/30 bg-sky-500/10 px-2 py-0.5 text-[11px] text-sky-200 transition hover:border-sky-400"
                    >
                      {name}
                    </button>
                  ))}
                </div>
              )}

              {extraSupport.length > 0 && (
                <div className="mt-2.5">
                  <p className="mb-1.5 font-mono text-[10px] uppercase tracking-wider text-slate-400">
                    Additional Mainboard Support ({extraSupport.length})
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {extraSupport.map((name) => (
                      <button
                        key={name}
                        type="button"
                        onClick={() => onInspectCard?.(name)}
                        className="rounded border border-slate-700 bg-slate-800/80 px-2 py-0.5 text-[11px] text-slate-200 transition hover:border-slate-500"
                      >
                        {name}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div>
              <p className="mb-1.5 font-mono text-[10px] uppercase tracking-wider text-emerald-400">
                Recipients / Demand Cards ({strategy.recipients.length})
              </p>
              <div className="flex flex-wrap gap-1.5">
                {strategy.recipients.map((name) => (
                  <button
                    key={name}
                    type="button"
                    onClick={() => onInspectCard?.(name)}
                    className="rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] text-emerald-200 transition hover:border-emerald-400"
                  >
                    {name}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <p className="font-mono text-[10px] uppercase tracking-wider text-slate-400">
                Directed Links in Preview ({matchingLinks.length}
                {(strategy.untruncated_edge_count ?? strategy.edge_count) > matchingLinks.length
                  ? ` of ${strategy.untruncated_edge_count ?? strategy.edge_count} total`
                  : ""}
                )
              </p>
              {truncatedDeckWide && (
                <span className="font-mono text-[10px] text-amber-300">
                  Preview capped at {intelligence.links.length} of {intelligence.total_links} deck links
                </span>
              )}
            </div>

            {matchingLinks.length === 0 ? (
              <p className="rounded border border-slate-800 bg-[#0f1520] px-3 py-2 text-slate-400">
                Edges for this theme were omitted from the top {intelligence.links.length}-link
                preview cap.
              </p>
            ) : (
              <div className="space-y-1.5">
                {matchingLinks.slice(0, 14).map((link: IntelligenceLink) => {
                  const linkKey = `${link.source}->${link.target}:${link.channel}`;
                  const isLinkOpen = expandedLinkKey === linkKey;
                  const evidence = isLinkOpen ? getLinkEvidence(intelligence, link) : null;

                  return (
                    <div
                      key={linkKey}
                      className="overflow-hidden rounded border border-slate-800 bg-[#0f1520]"
                    >
                      <button
                        type="button"
                        onClick={() =>
                          setExpandedLinkKey((cur) => (cur === linkKey ? null : linkKey))
                        }
                        className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left transition hover:bg-slate-800/40"
                      >
                        <span className="flex min-w-0 flex-wrap items-center gap-1.5 text-xs">
                          <span className="font-medium text-sky-200">{link.source}</span>
                          <ArrowRight className="h-3 w-3 shrink-0 text-slate-500" />
                          <span className="font-medium text-emerald-200">{link.target}</span>
                          <span className="rounded border border-slate-700 bg-slate-900 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                            {formatChannelLabel(link.channel)}
                          </span>
                        </span>
                        {isLinkOpen ? (
                          <ChevronDown className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                        ) : (
                          <ChevronRight className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                        )}
                      </button>

                      {isLinkOpen && evidence && (
                        <div className="grid gap-2 border-t border-slate-800 bg-[#080c12]/70 p-3 text-[11px] sm:grid-cols-2">
                          <div>
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-mono text-[10px] uppercase tracking-wider text-sky-400">
                                Provider (Provides)
                              </span>
                              <button
                                type="button"
                                onClick={() => onInspectCard?.(evidence.providerName)}
                                className="font-medium text-sky-300 hover:underline"
                              >
                                {evidence.providerName}
                              </button>
                            </div>
                            {evidence.providerSignals.map((sig, i) => (
                              <div
                                key={`${sig.channel}-${i}`}
                                className="mt-1.5 rounded border border-slate-800 bg-[#0f1520] p-2"
                              >
                                <div className="flex items-center justify-between font-mono text-[10px] text-slate-400">
                                  <span>{formatChannelLabel(sig.channel)}</span>
                                  <span>origin: {sig.origin}</span>
                                </div>
                                <p className="mt-1 text-slate-200">{sig.evidence}</p>
                              </div>
                            ))}
                          </div>

                          <div>
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-mono text-[10px] uppercase tracking-wider text-emerald-400">
                                Recipient (Uses)
                              </span>
                              <button
                                type="button"
                                onClick={() => onInspectCard?.(evidence.recipientName)}
                                className="font-medium text-emerald-300 hover:underline"
                              >
                                {evidence.recipientName}
                              </button>
                            </div>
                            {evidence.recipientSignals.map((sig, i) => (
                              <div
                                key={`${sig.channel}-${i}`}
                                className="mt-1.5 rounded border border-slate-800 bg-[#0f1520] p-2"
                              >
                                <div className="flex items-center justify-between font-mono text-[10px] text-slate-400">
                                  <span>{formatChannelLabel(sig.channel)}</span>
                                  <span>origin: {sig.origin}</span>
                                </div>
                                <p className="mt-1 text-slate-200">{sig.evidence}</p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })}
                {matchingLinks.length > 14 && (
                  <p className="font-mono text-[10px] text-slate-500">
                    Showing first 14 of {matchingLinks.length} previewed links for this theme.
                  </p>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </article>
  );
}

export function StrategyIntelligenceCard({
  intelligence,
  onInspectCard,
  onOpenSynergyExplorer,
}: StrategyIntelligenceCardProps) {
  if (!intelligence) {
    return null;
  }

  const { commanderThemes, otherThemes } = splitStrategies(intelligence);
  const linksTruncated = intelligence.total_links > intelligence.links.length;

  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5 sm:p-6">
      <div className="flex flex-col gap-3 border-b border-slate-800/80 pb-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex items-start gap-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-sky-500/30 bg-sky-500/10 text-sky-300">
            <FlaskConical className="h-4.5 w-4.5" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-sky-400">
                Card Intelligence V3 · Experimental Signals
              </p>
              <MetricExplainer
                explanation={METRIC_EXPLANATIONS.commander_intelligence}
                align="left"
              />
            </div>
            <h3 className="text-base font-semibold text-white">
              Commander Strategy &amp; Mechanical Link Evidence
            </h3>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="inline-flex items-center gap-1.5 rounded border border-slate-700 bg-[#0b1019] px-2.5 py-1 font-mono text-[11px] text-slate-300">
            <GitFork className="h-3.5 w-3.5 text-sky-400" />
            {intelligence.profiles.length} profiled · {intelligence.links.length}
            {linksTruncated ? `/${intelligence.total_links}` : ""} links
          </span>
          <span className="rounded border border-sky-500/35 bg-sky-500/10 px-2.5 py-1 font-mono text-[10px] uppercase text-sky-300">
            Separate from Power Rating
          </span>
          {onOpenSynergyExplorer && (
            <button
              type="button"
              onClick={() => onOpenSynergyExplorer()}
              className="rounded border border-amber-500/40 bg-amber-500/12 px-2.5 py-1 font-medium text-amber-200 transition hover:bg-amber-500/20"
            >
              Open Synergy Explorer
            </button>
          )}
        </div>
      </div>

      {(linksTruncated || intelligence.skipped.length > 0) && (
        <div className="mt-4 space-y-2">
          {linksTruncated && (
            <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3.5 py-2.5 text-xs text-amber-200">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
              <span>
                Link preview truncated: showing top{" "}
                <strong>{intelligence.links.length}</strong> of{" "}
                <strong>{intelligence.total_links}</strong> detected mechanical links
                (commander-adjacent edges prioritized).
              </span>
            </div>
          )}

          {intelligence.skipped.length > 0 && (
            <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3.5 py-2.5 text-xs text-amber-200">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
              <span>
                Skipped <strong>{intelligence.skipped.length}</strong> unresolved card
                {intelligence.skipped.length === 1 ? "" : "s"} during intelligence profiling:{" "}
                {intelligence.skipped.slice(0, 8).join(", ")}
                {intelligence.skipped.length > 8
                  ? ` (+${intelligence.skipped.length - 8} more)`
                  : ""}
                .
              </span>
            </div>
          )}
        </div>
      )}

      {intelligence.strategies.length === 0 ? (
        <div className="mt-4 space-y-3 rounded-lg border border-slate-800 bg-[#0b1019] p-4 text-xs text-slate-300">
          <div>
            <p className="font-semibold text-slate-200">
              Insufficient Evidence for Theme Clustering
            </p>
            <p className="mt-1 leading-relaxed text-slate-400">
              No mechanical synergy cluster reached the backend strategy threshold (≥3 direct
              commander-linked support cards, or ≥6 mainboard support cards across multiple
              payoffs). This reflects current Oracle pattern-matching coverage, not a judgment that
              the deck lacks cohesion.
            </p>
          </div>

          {intelligence.links.length > 0 && (
            <div className="border-t border-slate-800 pt-3">
              <p className="mb-2 font-mono text-[10px] uppercase tracking-wider text-slate-400">
                Incidental Pair Links Below Strategy Threshold ({intelligence.links.length})
              </p>
              <div className="flex flex-wrap gap-1.5">
                {intelligence.links.slice(0, 12).map((link, idx) => (
                  <button
                    key={`${link.source}-${link.target}-${idx}`}
                    type="button"
                    onClick={() => onInspectCard?.(link.source)}
                    className="inline-flex items-center gap-1 rounded border border-slate-700 bg-[#0f1520] px-2 py-1 text-[11px] text-slate-200 hover:border-sky-400"
                  >
                    <span className="text-sky-300">{link.source}</span>
                    <ArrowRight className="h-3 w-3 text-slate-500" />
                    <span className="text-emerald-300">{link.target}</span>
                    <span className="font-mono text-[10px] text-slate-400">
                      · {formatChannelLabel(link.channel)}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      ) : (
        <div className="mt-4 space-y-5">
          <div>
            <div className="mb-2.5 flex items-center justify-between">
              <h4 className="font-mono text-xs uppercase tracking-wider text-amber-300">
                Commander-Anchored Strategies ({commanderThemes.length})
              </h4>
            </div>
            {commanderThemes.length === 0 ? (
              <p className="rounded-lg border border-slate-800 bg-[#0b1019] px-4 py-3 text-xs text-slate-400">
                No commander-anchored theme met the ≥3 direct-support threshold under current
                Oracle pattern coverage.
              </p>
            ) : (
              <div className="space-y-3">
                {commanderThemes.map((strategy) => (
                  <StrategyPanel
                    key={strategy.archetype}
                    intelligence={intelligence}
                    strategy={strategy}
                    variant="commander"
                    onInspectCard={onInspectCard}
                  />
                ))}
              </div>
            )}
          </div>

          {otherThemes.length > 0 && (
            <div>
              <h4 className="mb-2.5 font-mono text-xs uppercase tracking-wider text-slate-400">
                Secondary / Mainboard Archetype Candidates ({otherThemes.length})
              </h4>
              <div className="space-y-3">
                {otherThemes.map((strategy) => (
                  <StrategyPanel
                    key={strategy.archetype}
                    intelligence={intelligence}
                    strategy={strategy}
                    variant="secondary"
                    onInspectCard={onInspectCard}
                  />
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
