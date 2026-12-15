import {
  AlertTriangle,
  ArrowRight,
  ChevronDown,
  ChevronRight,
  Crown,
  ExternalLink,
  Filter,
  GitFork,
  List,
  Network,
  Search,
  ShieldAlert,
  Sparkles,
  Swords,
  X,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import {
  type IntelligenceLink,
  formatArchetypeLabel,
  formatChannelLabel,
  getLinkEvidence,
} from "../lib/intelligence";
import { buildSynergyIndex, extractTwoHopChains, filterSynergyLinks } from "../lib/synergy";
import type { DeckAnalyzeResponse } from "../types/api";
import { SynergyGraphCanvas } from "./SynergyGraphCanvas";

interface SynergyExplorerProps {
  data: DeckAnalyzeResponse;
  initialFocusCard?: string | null;
  onInspectCard: (cardName: string) => void;
}

type ExplorerViewMode = "graph" | "list" | "limited";

export function SynergyExplorer({
  data,
  initialFocusCard = null,
  onInspectCard,
}: SynergyExplorerProps) {
  const [viewMode, setViewMode] = useState<ExplorerViewMode>("graph");
  const [selectedCard, setSelectedCard] = useState<string | null>(initialFocusCard);
  const [selectedLink, setSelectedLink] = useState<IntelligenceLink | null>(null);
  const [archetypeFilter, setArchetypeFilter] = useState("all");
  const [channelFilter, setChannelFilter] = useState("all");
  const [commanderOnly, setCommanderOnly] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [expandedListKeys, setExpandedListKeys] = useState<Record<string, boolean>>({});
  const [listLimit, setListLimit] = useState(25);

  useEffect(() => {
    setSelectedCard(initialFocusCard ?? null);
    setSelectedLink(null);
    if (initialFocusCard) {
      setViewMode((cur) => (cur === "limited" ? "graph" : cur));
    }
  }, [initialFocusCard, data.deck_hash]);

  const index = useMemo(() => buildSynergyIndex(data), [data]);
  const links = useMemo(() => data.intelligence?.links ?? [], [data.intelligence]);

  const filteredLinks = useMemo(
    () =>
      filterSynergyLinks(links, index, {
        selectedCard,
        archetype: archetypeFilter,
        channel: channelFilter,
        commanderOnly,
        searchQuery,
      }),
    [archetypeFilter, channelFilter, commanderOnly, index, links, searchQuery, selectedCard],
  );

  const chains = useMemo(
    () => extractTwoHopChains(filteredLinks, index.commanderNames, selectedCard, 18),
    [filteredLinks, index.commanderNames, selectedCard],
  );

  const selectedNode = useMemo(() => {
    if (!selectedCard) return null;
    return index.nodeByLowerName.get(selectedCard.trim().toLowerCase()) ?? null;
  }, [index.nodeByLowerName, selectedCard]);

  const selectedLinkEvidence = useMemo(() => {
    if (!data.intelligence || !selectedLink) return null;
    return getLinkEvidence(data.intelligence, selectedLink);
  }, [data.intelligence, selectedLink]);

  const exactCombos = [
    ...data.combos.two_card_combos,
    ...data.combos.three_card_combos,
    ...data.combos.four_plus_card_combos,
  ];

  const hasActiveFilters = Boolean(
    selectedCard ||
      archetypeFilter !== "all" ||
      channelFilter !== "all" ||
      commanderOnly ||
      searchQuery.trim(),
  );

  function resetFilters() {
    setSelectedCard(null);
    setSelectedLink(null);
    setArchetypeFilter("all");
    setChannelFilter("all");
    setCommanderOnly(false);
    setSearchQuery("");
    setListLimit(25);
  }

  function focusCard(name: string | null) {
    setSelectedCard(name);
    setSelectedLink(null);
    setListLimit(25);
  }

  function toggleListRow(key: string) {
    setExpandedListKeys((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  const commanderList = Array.from(index.commanderNames);

  return (
    <div className="space-y-6">
      {/* Header + 4-Category Distinction Strip */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5 sm:p-6">
        <div className="flex flex-col gap-3 border-b border-slate-800/80 pb-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-sky-400">
              Card Intelligence V3 · Interactive Network
            </p>
            <h2 className="mt-0.5 text-lg font-semibold text-white">
              Interactive Synergy Explorer
            </h2>
            <p className="mt-0.5 text-xs text-slate-400">
              Explore directed Oracle &amp; mechanical relationships alongside confirmed Spellbook
              combos and Commander Lens classifications — without synthetic frontend scores.
            </p>
          </div>

          <div className="inline-flex flex-wrap gap-1 rounded-lg border border-slate-800 bg-[#080c12] p-1">
            <button
              type="button"
              onClick={() => setViewMode("graph")}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                viewMode === "graph"
                  ? "bg-sky-500/15 text-sky-300 ring-1 ring-sky-500/35"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Network className="h-3.5 w-3.5" />
              Graph View
            </button>
            <button
              type="button"
              onClick={() => setViewMode("list")}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                viewMode === "list"
                  ? "bg-sky-500/15 text-sky-300 ring-1 ring-sky-500/35"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <List className="h-3.5 w-3.5" />
              Accessible List ({filteredLinks.length})
            </button>
            <button
              type="button"
              onClick={() => setViewMode("limited")}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                viewMode === "limited"
                  ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              Limited Support ({index.limitedSupportCards.length})
            </button>
          </div>
        </div>

        {/* 4-category evidence legend */}
        <div className="mt-4 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4 text-xs">
          <div className="rounded-lg border border-emerald-500/25 bg-[#0b1019] p-3">
            <p className="font-mono text-[10px] uppercase tracking-wider text-emerald-400">
              1. Confirmed Combos
            </p>
            <p className="mt-1 font-semibold text-white">
              {data.combo_warning
                ? "Lookup Unavailable"
                : `${exactCombos.length} exact (${data.combos.near_combos.length} near)`}
            </p>
            <p className="mt-0.5 text-[11px] text-slate-400">
              Verified Commander Spellbook lines.
            </p>
          </div>

          <div className="rounded-lg border border-sky-500/25 bg-[#0b1019] p-3">
            <p className="font-mono text-[10px] uppercase tracking-wider text-sky-400">
              2. Potential Mechanical Synergy
            </p>
            <p className="mt-1 font-semibold text-white">
              {data.intelligence
                ? `${index.shownLinks}${index.isTruncated ? ` / ${index.totalLinks}` : ""} links`
                : "Unavailable"}
            </p>
            <p className="mt-0.5 text-[11px] text-slate-400">
              Provides → Uses Oracle/type channel links.
            </p>
          </div>

          <div className="rounded-lg border border-amber-500/25 bg-[#0b1019] p-3">
            <p className="font-mono text-[10px] uppercase tracking-wider text-amber-400">
              3. Conditional / Lens Rules
            </p>
            <p className="mt-1 font-semibold text-white">
              {data.lens_evaluation.enablers.length} enablers ·{" "}
              {data.lens_evaluation.payoffs.length} payoffs
            </p>
            <p className="mt-0.5 text-[11px] text-slate-400">
              Active Commander Lens role classification.
            </p>
          </div>

          <div className="rounded-lg border border-slate-700 bg-[#0b1019] p-3">
            <p className="font-mono text-[10px] uppercase tracking-wider text-slate-400">
              4. Missing / Limited Evidence
            </p>
            <p className="mt-1 font-semibold text-white">
              {index.limitedSupportCards.length} low-link · {index.skippedCards.length} skipped
            </p>
            <p className="mt-0.5 text-[11px] text-slate-400">
              Pattern gaps do not prove a card is weak.
            </p>
          </div>
        </div>

        {/* Truncation Banner */}
        {index.isTruncated && (
          <div className="mt-4 flex items-start gap-2.5 rounded-lg border border-amber-500/35 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-200">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
            <span>
              <strong>Partial Graph Preview:</strong> Backend capped the preview at the top{" "}
              <strong>{index.shownLinks}</strong> of <strong>{index.totalLinks}</strong> detected
              mechanical links (commander-adjacent edges prioritized). Visible counts and graphs
              reflect this preview subset only.
            </span>
          </div>
        )}

        {/* Unavailable Intelligence Banner */}
        {!data.intelligence ? (
          <div className="mt-4 rounded-lg border border-amber-500/35 bg-[#0b1019] p-5 text-xs text-slate-300">
            <p className="font-semibold text-amber-200">
              Mechanical Intelligence Graph Unavailable
            </p>
            <p className="mt-1 leading-relaxed text-slate-400">
              The backend did not include a Card Intelligence payload for this response (for example,
              the imported deck exceeds 100 cards or came from an older response). Confirmed Spellbook
              combos and Commander Lens classifications remain inspectable below.
            </p>
          </div>
        ) : (
          <>
            {/* Filter Bar */}
            <div className="mt-4 space-y-3 rounded-lg border border-slate-800 bg-[#0b1019] p-3.5">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1 font-mono text-[10px] uppercase tracking-wider text-slate-400">
                  <Filter className="h-3 w-3" />
                  Focus &amp; Filters:
                </span>

                <label className="relative flex min-w-[180px] flex-1 items-center sm:max-w-xs">
                  <Search className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-slate-500" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Filter card name or channel..."
                    className="w-full rounded-md border border-slate-700 bg-[#0f1520] py-1.5 pl-8 pr-3 text-xs text-slate-100 placeholder:text-slate-500 focus:border-sky-500/60 focus:outline-none"
                  />
                </label>

                <select
                  aria-label="Select focus card"
                  value={selectedCard ?? ""}
                  onChange={(e) => focusCard(e.target.value || null)}
                  className="rounded-md border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500/60 focus:outline-none"
                >
                  <option value="">All Cards (Network Overview)</option>
                  {index.nodes.map((n) => (
                    <option key={n.name} value={n.name}>
                      {n.isCommander ? "★ " : ""}
                      {n.name} ({n.totalPreviewLinks} links)
                    </option>
                  ))}
                </select>

                <select
                  aria-label="Filter by strategy archetype"
                  value={archetypeFilter}
                  onChange={(e) => setArchetypeFilter(e.target.value)}
                  className="rounded-md border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500/60 focus:outline-none"
                >
                  <option value="all">All Strategies</option>
                  {index.availableArchetypes.map((arch) => (
                    <option key={arch} value={arch}>
                      {formatArchetypeLabel(arch)}
                    </option>
                  ))}
                </select>

                <select
                  aria-label="Filter by mechanical channel"
                  value={channelFilter}
                  onChange={(e) => setChannelFilter(e.target.value)}
                  className="rounded-md border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500/60 focus:outline-none"
                >
                  <option value="all">All Channels</option>
                  {index.availableChannels.map((ch) => (
                    <option key={ch} value={ch}>
                      {formatChannelLabel(ch)}
                    </option>
                  ))}
                </select>

                <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-xs text-slate-300">
                  <input
                    type="checkbox"
                    checked={commanderOnly}
                    onChange={(e) => setCommanderOnly(e.target.checked)}
                    className="accent-amber-500"
                  />
                  Commander-related only
                </label>

                {hasActiveFilters && (
                  <button
                    type="button"
                    onClick={resetFilters}
                    className="inline-flex items-center gap-1 rounded-md border border-slate-700 px-2.5 py-1.5 text-xs text-slate-300 hover:border-amber-400 hover:text-amber-300"
                  >
                    <X className="h-3 w-3" />
                    Reset
                  </button>
                )}
              </div>

              {commanderList.length > 0 && (
                <div className="flex flex-wrap items-center gap-1.5 text-xs">
                  <span className="text-[11px] text-slate-500">Quick focus:</span>
                  {commanderList.map((cmdName) => {
                    const active =
                      selectedCard?.trim().toLowerCase() === cmdName.trim().toLowerCase();
                    return (
                      <button
                        key={cmdName}
                        type="button"
                        onClick={() => focusCard(active ? null : cmdName)}
                        className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[11px] transition ${
                          active
                            ? "border-amber-500/50 bg-amber-500/15 text-amber-200"
                            : "border-slate-700 bg-[#0f1520] text-slate-300 hover:border-amber-500/40"
                        }`}
                      >
                        <Crown className="h-3 w-3 text-amber-400" />
                        {cmdName}
                      </button>
                    );
                  })}
                  {selectedCard && (
                    <button
                      type="button"
                      onClick={() => focusCard(null)}
                      className="rounded border border-slate-700 px-2 py-0.5 text-[11px] text-slate-400 hover:text-white"
                    >
                      Back to Overview
                    </button>
                  )}
                </div>
              )}
            </div>

            {/* VIEW MODE: GRAPH */}
            {viewMode === "graph" && (
              <div className="mt-4 grid gap-4 lg:grid-cols-[1fr_340px]">
                <SynergyGraphCanvas
                  links={filteredLinks}
                  index={index}
                  selectedCard={selectedCard}
                  selectedLink={selectedLink}
                  onSelectCard={(name) => focusCard(name)}
                  onSelectLink={(link) => setSelectedLink(link)}
                />

                {/* Side Selection & Evidence Panel */}
                <aside className="flex flex-col justify-between rounded-xl border border-slate-800 bg-[#0b1019] p-4 text-xs">
                  {selectedLink && selectedLinkEvidence ? (
                    <div className="space-y-3">
                      <div className="flex items-start justify-between gap-2 border-b border-slate-800 pb-2.5">
                        <div>
                          <p className="font-mono text-[10px] uppercase tracking-wider text-amber-400">
                            Selected Mechanical Link
                          </p>
                          <p className="mt-1 font-semibold text-white">
                            {selectedLinkEvidence.providerName} →{" "}
                            {selectedLinkEvidence.recipientName}
                          </p>
                          <span className="mt-1 inline-block rounded border border-sky-500/35 bg-sky-500/10 px-1.5 py-0.5 font-mono text-[10px] text-sky-300">
                            {formatChannelLabel(selectedLinkEvidence.channel)}
                          </span>
                        </div>
                        <button
                          type="button"
                          onClick={() => setSelectedLink(null)}
                          aria-label="Clear selected link"
                          className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
                        >
                          <X className="h-3.5 w-3.5" />
                        </button>
                      </div>

                      <div>
                        <div className="flex items-center justify-between">
                          <span className="font-mono text-[10px] uppercase tracking-wider text-sky-400">
                            Provider (Provides)
                          </span>
                          <button
                            type="button"
                            onClick={() => onInspectCard(selectedLinkEvidence.providerName)}
                            className="inline-flex items-center gap-1 text-[11px] text-sky-300 hover:underline"
                          >
                            {selectedLinkEvidence.providerName}
                            <ExternalLink className="h-3 w-3" />
                          </button>
                        </div>
                        {selectedLinkEvidence.providerSignals.map((sig, idx) => (
                          <div
                            key={idx}
                            className="mt-1.5 rounded border border-slate-800 bg-[#0f1520] p-2.5"
                          >
                            <p className="font-mono text-[10px] text-slate-400">
                              origin: {sig.origin}
                            </p>
                            <p className="mt-1 text-slate-200">{sig.evidence}</p>
                          </div>
                        ))}
                      </div>

                      <div>
                        <div className="flex items-center justify-between">
                          <span className="font-mono text-[10px] uppercase tracking-wider text-emerald-400">
                            Recipient (Uses)
                          </span>
                          <button
                            type="button"
                            onClick={() => onInspectCard(selectedLinkEvidence.recipientName)}
                            className="inline-flex items-center gap-1 text-[11px] text-emerald-300 hover:underline"
                          >
                            {selectedLinkEvidence.recipientName}
                            <ExternalLink className="h-3 w-3" />
                          </button>
                        </div>
                        {selectedLinkEvidence.recipientSignals.map((sig, idx) => (
                          <div
                            key={idx}
                            className="mt-1.5 rounded border border-slate-800 bg-[#0f1520] p-2.5"
                          >
                            <p className="font-mono text-[10px] text-slate-400">
                              origin: {sig.origin}
                            </p>
                            <p className="mt-1 text-slate-200">{sig.evidence}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : selectedNode ? (
                    <div className="space-y-3">
                      <div className="border-b border-slate-800 pb-2.5">
                        <p className="font-mono text-[10px] uppercase tracking-wider text-sky-400">
                          Focused Card Node
                        </p>
                        <h4 className="mt-1 text-sm font-semibold text-white">
                          {selectedNode.name}
                        </h4>
                        <div className="mt-1.5 flex flex-wrap gap-1.5 font-mono text-[10px]">
                          <span className="rounded border border-sky-500/35 bg-sky-500/10 px-1.5 py-0.5 text-sky-300">
                            {selectedNode.providesCount} provides
                          </span>
                          <span className="rounded border border-emerald-500/35 bg-emerald-500/10 px-1.5 py-0.5 text-emerald-300">
                            {selectedNode.usesCount} uses
                          </span>
                          {selectedNode.lensRole && selectedNode.lensRole !== "neutral" && (
                            <span className="rounded border border-amber-500/35 bg-amber-500/10 px-1.5 py-0.5 text-amber-300">
                              lens: {selectedNode.lensRole}
                            </span>
                          )}
                        </div>
                      </div>

                      <div className="max-h-56 space-y-1.5 overflow-y-auto pr-1">
                        {filteredLinks.slice(0, 20).map((link, idx) => (
                          <button
                            key={`${link.source}-${link.target}-${link.channel}-${idx}`}
                            type="button"
                            onClick={() => setSelectedLink(link)}
                            className="flex w-full items-center justify-between gap-2 rounded border border-slate-800 bg-[#0f1520] px-2.5 py-1.5 text-left hover:border-amber-400"
                          >
                            <span className="min-w-0 truncate text-[11px] text-slate-200">
                              {link.source} → {link.target}
                            </span>
                            <span className="shrink-0 font-mono text-[10px] text-sky-300">
                              {formatChannelLabel(link.channel)}
                            </span>
                          </button>
                        ))}
                      </div>

                      <button
                        type="button"
                        onClick={() => onInspectCard(selectedNode.name)}
                        className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/12 px-3 py-2 font-medium text-amber-200 transition hover:bg-amber-500/20"
                      >
                        <ExternalLink className="h-3.5 w-3.5" />
                        Open Full Card Inspector
                      </button>
                    </div>
                  ) : (
                    <div className="space-y-3 text-slate-400">
                      <p className="font-mono text-[10px] uppercase tracking-wider text-slate-300">
                        Inspector Guide
                      </p>
                      <p className="leading-relaxed">
                        Click any <strong>card node</strong> in the graph to open its incoming
                        (Enabled By) and outgoing (Supports) ego-graph, or click any{" "}
                        <strong>directed arrow</strong> to read exact Oracle evidence.
                      </p>
                      <p className="leading-relaxed text-slate-500">
                        Use the dropdowns above to isolate a strategy archetype, mechanical channel,
                        or commander-connected lines.
                      </p>
                    </div>
                  )}
                </aside>
              </div>
            )}

            {/* VIEW MODE: ACCESSIBLE LIST */}
            {viewMode === "list" && (
              <div className="mt-4 space-y-2.5">
                {filteredLinks.length === 0 ? (
                  <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-6 text-center text-xs text-slate-400">
                    No directed links match the current filters.
                  </div>
                ) : (
                  <>
                    {filteredLinks.slice(0, listLimit).map((link, idx) => {
                      const rowKey = `${link.source}->${link.target}:${link.channel}:${idx}`;
                      const isOpen = Boolean(expandedListKeys[rowKey]);
                      const ev = isOpen && data.intelligence ? getLinkEvidence(data.intelligence, link) : null;
                      return (
                        <div
                          key={rowKey}
                          className="overflow-hidden rounded-lg border border-slate-800 bg-[#0b1019]"
                        >
                          <button
                            type="button"
                            onClick={() => toggleListRow(rowKey)}
                            aria-expanded={isOpen}
                            className="flex w-full items-center justify-between gap-3 px-4 py-2.5 text-left text-xs transition hover:bg-slate-800/40"
                          >
                            <div className="flex min-w-0 flex-wrap items-center gap-2">
                              <span className="font-medium text-sky-200">{link.source}</span>
                              <ArrowRight className="h-3.5 w-3.5 shrink-0 text-slate-500" />
                              <span className="font-medium text-emerald-200">{link.target}</span>
                              <span className="rounded border border-slate-700 bg-slate-900 px-2 py-0.5 font-mono text-[10px] text-slate-300">
                                {formatChannelLabel(link.channel)}
                              </span>
                            </div>
                            {isOpen ? (
                              <ChevronDown className="h-4 w-4 shrink-0 text-slate-400" />
                            ) : (
                              <ChevronRight className="h-4 w-4 shrink-0 text-slate-400" />
                            )}
                          </button>

                          {isOpen && ev && (
                            <div className="space-y-3 border-t border-slate-800 bg-[#080c12]/70 p-4 text-xs">
                              <div className="grid gap-3 sm:grid-cols-2">
                                <div className="rounded border border-slate-800 bg-[#0f1520] p-3">
                                  <div className="flex items-center justify-between">
                                    <span className="font-mono text-[10px] uppercase tracking-wider text-sky-400">
                                      Provides ({ev.providerName})
                                    </span>
                                    <div className="flex gap-2">
                                      <button
                                        type="button"
                                        onClick={() => {
                                          focusCard(ev.providerName);
                                          setViewMode("graph");
                                        }}
                                        className="text-[11px] text-sky-300 hover:underline"
                                      >
                                        Graph
                                      </button>
                                      <button
                                        type="button"
                                        onClick={() => onInspectCard(ev.providerName)}
                                        className="text-[11px] text-amber-300 hover:underline"
                                      >
                                        Inspect
                                      </button>
                                    </div>
                                  </div>
                                  {ev.providerSignals.map((sig, i) => (
                                    <p key={i} className="mt-1.5 text-[11px] text-slate-200">
                                      <span className="font-mono text-slate-500">[{sig.origin}]</span>{" "}
                                      {sig.evidence}
                                    </p>
                                  ))}
                                </div>

                                <div className="rounded border border-slate-800 bg-[#0f1520] p-3">
                                  <div className="flex items-center justify-between">
                                    <span className="font-mono text-[10px] uppercase tracking-wider text-emerald-400">
                                      Uses ({ev.recipientName})
                                    </span>
                                    <div className="flex gap-2">
                                      <button
                                        type="button"
                                        onClick={() => {
                                          focusCard(ev.recipientName);
                                          setViewMode("graph");
                                        }}
                                        className="text-[11px] text-emerald-300 hover:underline"
                                      >
                                        Graph
                                      </button>
                                      <button
                                        type="button"
                                        onClick={() => onInspectCard(ev.recipientName)}
                                        className="text-[11px] text-amber-300 hover:underline"
                                      >
                                        Inspect
                                      </button>
                                    </div>
                                  </div>
                                  {ev.recipientSignals.map((sig, i) => (
                                    <p key={i} className="mt-1.5 text-[11px] text-slate-200">
                                      <span className="font-mono text-slate-500">[{sig.origin}]</span>{" "}
                                      {sig.evidence}
                                    </p>
                                  ))}
                                </div>
                              </div>
                            </div>
                          )}
                        </div>
                      );
                    })}

                    {filteredLinks.length > listLimit && (
                      <button
                        type="button"
                        onClick={() => setListLimit((n) => n + 25)}
                        className="w-full rounded-lg border border-slate-800 bg-[#0b1019] py-2 text-xs font-medium text-sky-300 hover:border-sky-500/40"
                      >
                        Show 25 more links ({filteredLinks.length - listLimit} remaining)
                      </button>
                    )}
                  </>
                )}
              </div>
            )}

            {/* VIEW MODE: LIMITED DETECTED SUPPORT */}
            {viewMode === "limited" && (
              <div className="mt-4 space-y-4 text-xs">
                <div className="rounded-lg border border-sky-500/30 bg-sky-500/10 px-4 py-3 text-slate-200">
                  <strong>Neutral Coverage Notice:</strong> Cards listed below have 0–1 mechanical
                  links in the current preview (or were unresolved).{" "}
                  <span className="text-sky-200">
                    Missing recognition does NOT mean a card is bad
                  </span>{" "}
                  — generic mana ramp, targeted interaction, protection, and niche mechanics outside
                  current Oracle regexes naturally appear here.
                </div>

                {index.skippedCards.length > 0 && (
                  <div className="rounded-lg border border-amber-500/35 bg-[#0b1019] p-3.5">
                    <p className="font-mono text-[10px] uppercase tracking-wider text-amber-300">
                      Unresolved &amp; Skipped Cards ({index.skippedCards.length})
                    </p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {index.skippedCards.map((name) => (
                        <button
                          key={name}
                          type="button"
                          onClick={() => onInspectCard(name)}
                          className="rounded border border-amber-500/35 bg-amber-500/10 px-2 py-0.5 text-[11px] text-amber-200 hover:border-amber-400"
                        >
                          {name}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {index.limitedSupportCards.length === 0 ? (
                  <p className="rounded-lg border border-slate-800 bg-[#0b1019] p-4 text-slate-400">
                    Every resolved non-land card participates in at least 2 preview links.
                  </p>
                ) : (
                  <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                    {index.limitedSupportCards.map((node) => (
                      <button
                        key={node.name}
                        type="button"
                        onClick={() => onInspectCard(node.name)}
                        className="flex items-center justify-between gap-2 rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2 text-left transition hover:border-amber-400"
                      >
                        <div className="min-w-0">
                          <p className="truncate font-medium text-slate-100">{node.name}</p>
                          <p className="truncate font-mono text-[10px] text-slate-400">
                            {node.roles.join(", ") || "utility"}
                            {node.lensRole && node.lensRole !== "neutral"
                              ? ` · lens: ${node.lensRole}`
                              : ""}
                          </p>
                        </div>
                        <span className="shrink-0 rounded border border-slate-700 bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                          {node.totalPreviewLinks} link{node.totalPreviewLinks === 1 ? "" : "s"}
                        </span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </section>

      {/* Multi-Card Relationships + Conditional Lens Interactions */}
      <section className="grid gap-4 lg:grid-cols-2">
        {/* Confirmed Combos */}
        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
          <div className="flex items-center justify-between gap-2 border-b border-slate-800/80 pb-3">
            <div className="flex items-center gap-2">
              <Swords className="h-4 w-4 text-emerald-400" />
              <h3 className="text-sm font-semibold text-white">Confirmed Multi-Card Combos</h3>
            </div>
            <span className="font-mono text-[10px] text-emerald-300">
              {data.combo_warning ? "Unavailable" : `${exactCombos.length} exact`}
            </span>
          </div>

          {data.combo_warning ? (
            <p className="mt-3 text-xs text-amber-300">
              Commander Spellbook lookup unavailable — confirmed combo matches are unknown.
            </p>
          ) : exactCombos.length === 0 ? (
            <p className="mt-3 text-xs text-slate-400">
              No exact multi-card Spellbook combos detected in this list.
            </p>
          ) : (
            <div className="mt-3 space-y-2">
              {exactCombos.slice(0, 8).map((combo) => (
                <div
                  key={combo.id}
                  className="rounded-lg border border-slate-800 bg-[#0b1019] p-3 text-xs"
                >
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="rounded border border-emerald-500/35 bg-emerald-500/10 px-1.5 py-0.5 font-mono text-[10px] text-emerald-300">
                      {combo.piece_count}-CARD COMBO
                    </span>
                    {combo.uses_commander && (
                      <span className="rounded border border-amber-500/35 bg-amber-500/10 px-1.5 py-0.5 font-mono text-[10px] text-amber-300">
                        Uses Commander
                      </span>
                    )}
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {combo.pieces.map((piece) => (
                      <button
                        key={piece.name}
                        type="button"
                        onClick={() => onInspectCard(piece.name)}
                        className="rounded border border-slate-700 bg-[#0f1520] px-2 py-0.5 text-[11px] text-slate-200 hover:border-amber-400"
                      >
                        {piece.name}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Potential 2-Hop Mechanical Chains */}
        <div className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
          <div className="flex items-center justify-between gap-2 border-b border-slate-800/80 pb-3">
            <div className="flex items-center gap-2">
              <GitFork className="h-4 w-4 text-sky-400" />
              <h3 className="text-sm font-semibold text-white">
                Potential 2-Hop Mechanical Chains
              </h3>
            </div>
            <span className="font-mono text-[10px] text-slate-400">Not confirmed combos</span>
          </div>

          {chains.length === 0 ? (
            <p className="mt-3 text-xs text-slate-400">
              No 3-card directed mechanical chains (A → B → C) found within the current preview
              links.
            </p>
          ) : (
            <div className="mt-3 space-y-2">
              {chains.slice(0, 8).map((chain, idx) => (
                <div
                  key={`${chain.first}-${chain.bridge}-${chain.third}-${idx}`}
                  className="flex flex-wrap items-center gap-1.5 rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2 text-xs"
                >
                  <button
                    type="button"
                    onClick={() => onInspectCard(chain.first)}
                    className="rounded border border-sky-500/30 bg-sky-500/10 px-1.5 py-0.5 text-[11px] text-sky-200 hover:border-sky-400"
                  >
                    {chain.first}
                  </button>
                  <span className="font-mono text-[10px] text-slate-400">
                    —{formatChannelLabel(chain.firstChannel)}→
                  </span>
                  <button
                    type="button"
                    onClick={() => onInspectCard(chain.bridge)}
                    className="rounded border border-amber-500/30 bg-amber-500/10 px-1.5 py-0.5 text-[11px] text-amber-200 hover:border-amber-400"
                  >
                    {chain.bridge}
                  </button>
                  <span className="font-mono text-[10px] text-slate-400">
                    —{formatChannelLabel(chain.secondChannel)}→
                  </span>
                  <button
                    type="button"
                    onClick={() => onInspectCard(chain.third)}
                    className="rounded border border-emerald-500/30 bg-emerald-500/10 px-1.5 py-0.5 text-[11px] text-emerald-200 hover:border-emerald-400"
                  >
                    {chain.third}
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Conditional / Lens Interactions Strip */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5">
        <div className="flex items-center gap-2 border-b border-slate-800/80 pb-3">
          <Sparkles className="h-4 w-4 text-amber-400" />
          <h3 className="text-sm font-semibold text-white">
            Conditional &amp; Commander Lens Role Interactions
          </h3>
        </div>

        <div className="mt-3 grid gap-3 md:grid-cols-4 text-xs">
          <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3">
            <p className="font-mono text-[10px] uppercase tracking-wider text-sky-400">
              Enablers ({data.lens_evaluation.enablers.length})
            </p>
            <div className="mt-2 flex flex-wrap gap-1">
              {data.lens_evaluation.enablers.slice(0, 12).map((n) => (
                <button
                  key={n}
                  type="button"
                  onClick={() => onInspectCard(n)}
                  className="rounded border border-sky-500/30 bg-sky-500/10 px-1.5 py-0.5 text-[11px] text-sky-200 hover:border-sky-400"
                >
                  {n}
                </button>
              ))}
            </div>
          </div>

          <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3">
            <p className="font-mono text-[10px] uppercase tracking-wider text-emerald-400">
              Payoffs ({data.lens_evaluation.payoffs.length})
            </p>
            <div className="mt-2 flex flex-wrap gap-1">
              {data.lens_evaluation.payoffs.slice(0, 12).map((n) => (
                <button
                  key={n}
                  type="button"
                  onClick={() => onInspectCard(n)}
                  className="rounded border border-emerald-500/30 bg-emerald-500/10 px-1.5 py-0.5 text-[11px] text-emerald-200 hover:border-emerald-400"
                >
                  {n}
                </button>
              ))}
            </div>
          </div>

          <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3">
            <p className="font-mono text-[10px] uppercase tracking-wider text-amber-400">
              Multipliers ({data.lens_evaluation.multipliers.length})
            </p>
            <div className="mt-2 flex flex-wrap gap-1">
              {data.lens_evaluation.multipliers.slice(0, 12).map((n) => (
                <button
                  key={n}
                  type="button"
                  onClick={() => onInspectCard(n)}
                  className="rounded border border-amber-500/30 bg-amber-500/10 px-1.5 py-0.5 text-[11px] text-amber-200 hover:border-amber-400"
                >
                  {n}
                </button>
              ))}
            </div>
          </div>

          <div className="rounded-lg border border-rose-500/25 bg-[#0b1019] p-3">
            <p className="flex items-center gap-1 font-mono text-[10px] uppercase tracking-wider text-rose-400">
              <ShieldAlert className="h-3 w-3" />
              Anti-Synergies ({data.lens_evaluation.anti_synergies.length})
            </p>
            <div className="mt-2 flex flex-wrap gap-1">
              {data.lens_evaluation.anti_synergies.length === 0 ? (
                <span className="text-slate-500">None flagged by lens rules.</span>
              ) : (
                data.lens_evaluation.anti_synergies.map((adj) => (
                  <button
                    key={adj.card_name}
                    type="button"
                    onClick={() => onInspectCard(adj.card_name)}
                    className="rounded border border-rose-500/35 bg-rose-500/10 px-1.5 py-0.5 text-[11px] text-rose-200 hover:border-rose-400"
                  >
                    {adj.card_name}
                  </button>
                ))
              )}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
