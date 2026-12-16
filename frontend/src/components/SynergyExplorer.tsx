import {
  AlertTriangle,
  ArrowRight,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Crown,
  ExternalLink,
  Filter,
  GitFork,
  History,
  List,
  Loader2,
  Network,
  Search,
  ShieldAlert,
  Sparkles,
  Swords,
  X,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";

import { queryIntelligenceLinks } from "../lib/api";
import {
  type IntelligenceLink,
  buildIntelligenceLinkQueryPayload,
  formatArchetypeLabel,
  formatChannelLabel,
  getLinkEvidence,
  isLiveLinkQueryEligible,
} from "../lib/intelligence";
import { buildSynergyIndex, extractTwoHopChains, filterSynergyLinks } from "../lib/synergy";
import type { DeckAnalyzeResponse, IntelligenceLinkQueryResponse } from "../types/api";
import { SynergyGraphCanvas } from "./SynergyGraphCanvas";

const PAGE_SIZE = 200;

interface SynergyExplorerProps {
  data: DeckAnalyzeResponse;
  initialFocusCard?: string | null;
  isHistoricalSnapshot?: boolean;
  onInspectCard: (cardName: string) => void;
}

type ExplorerViewMode = "graph" | "list" | "limited";

interface DisplayedTwoHopChain {
  first: string;
  bridge: string;
  third: string;
  firstChannelLabel: string;
  secondChannelLabel: string;
  involvesCommander: boolean;
}

export function SynergyExplorer({
  data,
  initialFocusCard = null,
  isHistoricalSnapshot = false,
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

  const [pageOffset, setPageOffset] = useState(0);
  const [livePage, setLivePage] = useState<IntelligenceLinkQueryResponse | null>(null);
  const [liveLoading, setLiveLoading] = useState(false);
  const [liveError, setLiveError] = useState<string | null>(null);
  const requestSeqRef = useRef(0);

  useEffect(() => {
    setSelectedCard(initialFocusCard ?? null);
    setSelectedLink(null);
    setPageOffset(0);
    setListLimit(25);
    if (initialFocusCard) {
      setViewMode((cur) => (cur === "limited" ? "graph" : cur));
    }
  }, [initialFocusCard, data.deck_hash]);

  useEffect(() => {
    setArchetypeFilter("all");
    setChannelFilter("all");
    setCommanderOnly(false);
    setSearchQuery("");
    setExpandedListKeys({});
  }, [data.deck_hash]);

  useEffect(() => {
    setPageOffset(0);
    setSelectedLink(null);
    setLivePage(null);
    setLiveLoading(false);
    setLiveError(null);
  }, [data.deck_hash, isHistoricalSnapshot]);

  const index = useMemo(() => buildSynergyIndex(data), [data]);

  const liveEligibility = useMemo(
    () => isLiveLinkQueryEligible(data.intelligence, isHistoricalSnapshot),
    [data.intelligence, isHistoricalSnapshot],
  );

  useEffect(() => {
    if (!liveEligibility.eligible) {
      requestSeqRef.current += 1;
      setLivePage(null);
      setLiveLoading(false);
      setLiveError(null);
      return;
    }

    const payload = buildIntelligenceLinkQueryPayload(data.intelligence, {
      cardName: selectedCard,
      archetype: archetypeFilter,
      offset: pageOffset,
      limit: PAGE_SIZE,
    });

    if (!payload) {
      requestSeqRef.current += 1;
      setLivePage(null);
      setLiveLoading(false);
      setLiveError(null);
      return;
    }

    const seq = ++requestSeqRef.current;
    const controller = new AbortController();
    setLiveLoading(true);
    setLiveError(null);

    queryIntelligenceLinks(payload, controller.signal)
      .then((response) => {
        if (seq !== requestSeqRef.current) return;
        setLivePage(response);
        setLiveLoading(false);
      })
      .catch((err: unknown) => {
        if (
          controller.signal.aborted ||
          (err instanceof DOMException && err.name === "AbortError")
        ) {
          return;
        }
        if (seq !== requestSeqRef.current) return;
        setLivePage(null);
        setLiveLoading(false);
        setLiveError(
          err instanceof Error
            ? `${err.message}. Falling back to the initial ${index.shownLinks}-link preview.`
            : `Full graph pagination failed. Falling back to the initial ${index.shownLinks}-link preview.`,
        );
      });

    return () => {
      controller.abort();
    };
  }, [
    archetypeFilter,
    data.intelligence,
    index.shownLinks,
    liveEligibility.eligible,
    pageOffset,
    selectedCard,
  ]);

  const activeLinks = useMemo(
    () => (livePage ? livePage.links : (data.intelligence?.links ?? [])),
    [data.intelligence, livePage],
  );

  const availableChannels = useMemo(() => {
    const merged = new Set(index.availableChannels);
    for (const link of activeLinks) {
      merged.add(link.channel);
    }
    return Array.from(merged).sort();
  }, [activeLinks, index.availableChannels]);

  const filteredLinks = useMemo(
    () =>
      filterSynergyLinks(activeLinks, index, {
        selectedCard,
        archetype: archetypeFilter,
        channel: channelFilter,
        commanderOnly,
        searchQuery,
      }),
    [activeLinks, archetypeFilter, channelFilter, commanderOnly, index, searchQuery, selectedCard],
  );

  const { displayedChains, matchingServerChainCount } = useMemo((): {
    displayedChains: DisplayedTwoHopChain[];
    matchingServerChainCount: number;
  } => {
    if (!livePage) {
      const previewChains = extractTwoHopChains(
        filteredLinks,
        index.commanderNames,
        selectedCard,
        12,
      );
      return {
        displayedChains: previewChains.map((c) => ({
          first: c.first,
          bridge: c.bridge,
          third: c.third,
          firstChannelLabel: formatChannelLabel(c.firstChannel),
          secondChannelLabel: formatChannelLabel(c.secondChannel),
          involvesCommander: c.involvesCommander,
        })),
        matchingServerChainCount: previewChains.length,
      };
    }

    const commanderLower = new Set(
      Array.from(index.commanderNames).map((n) => n.trim().toLowerCase()),
    );
    const channelsByPair = new Map<string, string[]>();
    for (const link of activeLinks) {
      const pairKey = `${link.source.trim().toLowerCase()}->${link.target.trim().toLowerCase()}`;
      const existing = channelsByPair.get(pairKey) ?? [];
      if (!existing.includes(link.channel)) {
        existing.push(link.channel);
        channelsByPair.set(pairKey, existing);
      }
    }

    const focusLower = selectedCard?.trim().toLowerCase() ?? null;
    const queryLower = searchQuery.trim().toLowerCase();

    const matched: DisplayedTwoHopChain[] = [];
    for (const [first, bridge, third] of livePage.two_hop_chains) {
      const fLower = first.trim().toLowerCase();
      const bLower = bridge.trim().toLowerCase();
      const tLower = third.trim().toLowerCase();
      const involvesCommander =
        commanderLower.has(fLower) || commanderLower.has(bLower) || commanderLower.has(tLower);
      if (commanderOnly && !involvesCommander) continue;

      const leg1Channels = channelsByPair.get(`${fLower}->${bLower}`) ?? [];
      const leg2Channels = channelsByPair.get(`${bLower}->${tLower}`) ?? [];
      if (
        channelFilter !== "all" &&
        !leg1Channels.includes(channelFilter) &&
        !leg2Channels.includes(channelFilter)
      ) {
        continue;
      }

      const firstChannelLabel =
        leg1Channels.length === 0
          ? "cross-page link"
          : leg1Channels.length === 1
            ? formatChannelLabel(leg1Channels[0])
            : `${formatChannelLabel(leg1Channels[0])} (+${leg1Channels.length - 1})`;
      const secondChannelLabel =
        leg2Channels.length === 0
          ? "cross-page link"
          : leg2Channels.length === 1
            ? formatChannelLabel(leg2Channels[0])
            : `${formatChannelLabel(leg2Channels[0])} (+${leg2Channels.length - 1})`;

      if (queryLower) {
        const hitsText =
          fLower.includes(queryLower) ||
          bLower.includes(queryLower) ||
          tLower.includes(queryLower) ||
          firstChannelLabel.toLowerCase().includes(queryLower) ||
          secondChannelLabel.toLowerCase().includes(queryLower);
        if (!hitsText) continue;
      }

      matched.push({
        first,
        bridge,
        third,
        firstChannelLabel,
        secondChannelLabel,
        involvesCommander,
      });
    }

    matched.sort((a, b) => {
      if (focusLower) {
        const aFocus =
          a.first.trim().toLowerCase() === focusLower ||
          a.bridge.trim().toLowerCase() === focusLower ||
          a.third.trim().toLowerCase() === focusLower;
        const bFocus =
          b.first.trim().toLowerCase() === focusLower ||
          b.bridge.trim().toLowerCase() === focusLower ||
          b.third.trim().toLowerCase() === focusLower;
        if (aFocus !== bFocus) return aFocus ? -1 : 1;
      }
      if (a.involvesCommander !== b.involvesCommander) {
        return a.involvesCommander ? -1 : 1;
      }
      return (
        a.first.localeCompare(b.first) ||
        a.bridge.localeCompare(b.bridge) ||
        a.third.localeCompare(b.third)
      );
    });

    return {
      displayedChains: matched.slice(0, 12),
      matchingServerChainCount: matched.length,
    };
  }, [
    activeLinks,
    channelFilter,
    commanderOnly,
    filteredLinks,
    index.commanderNames,
    livePage,
    searchQuery,
    selectedCard,
  ]);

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

  const hasClientSubFilters = Boolean(
    channelFilter !== "all" || commanderOnly || searchQuery.trim(),
  );

  const hasActiveFilters = Boolean(
    selectedCard || archetypeFilter !== "all" || hasClientSubFilters,
  );

  function resetFilters() {
    setSelectedCard(null);
    setSelectedLink(null);
    setArchetypeFilter("all");
    setChannelFilter("all");
    setCommanderOnly(false);
    setSearchQuery("");
    setPageOffset(0);
    setListLimit(25);
  }

  function focusCard(name: string | null) {
    setSelectedCard(name);
    setSelectedLink(null);
    setPageOffset(0);
    setListLimit(25);
  }

  function changeArchetypeFilter(value: string) {
    setArchetypeFilter(value);
    setSelectedLink(null);
    setPageOffset(0);
    setListLimit(25);
  }

  function toggleListRow(key: string) {
    setExpandedListKeys((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  const commanderList = Array.from(index.commanderNames);
  const currentPage = Math.floor(pageOffset / PAGE_SIZE) + 1;
  const totalPages = livePage ? Math.max(1, Math.ceil(livePage.total_matching_links / PAGE_SIZE)) : 1;
  const pageRangeStart =
    livePage && livePage.total_matching_links > 0 ? Math.min(pageOffset + 1, livePage.total_matching_links) : 0;
  const pageRangeEnd = livePage ? Math.min(pageOffset + livePage.links.length, livePage.total_matching_links) : 0;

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
              {livePage
                ? `${livePage.links.length} shown · ${livePage.total_matching_links} matching`
                : data.intelligence
                  ? `${index.shownLinks}${index.isTruncated ? ` / ${index.totalLinks}` : ""} links`
                  : "Unavailable"}
            </p>
            <p className="mt-0.5 text-[11px] text-slate-400">
              {livePage
                ? `Page ${currentPage} of ${totalPages} (${index.totalLinks} deck total) · Provides → Uses.`
                : "Provides → Uses Oracle/type channel links."}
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

        {/* Historical Snapshot Lock / Live Pagination / Partial Preview Banners */}
        {isHistoricalSnapshot && index.isTruncated ? (
          <div className="mt-4 flex items-start gap-2.5 rounded-lg border border-sky-500/35 bg-sky-500/10 px-4 py-2.5 text-xs text-sky-100">
            <History className="mt-0.5 h-4 w-4 shrink-0 text-sky-300" />
            <span>
              <strong>Historical Snapshot Preview:</strong> Saved historical snapshots preserve
              only their captured <strong>{index.shownLinks}</strong> of{" "}
              <strong>{index.totalLinks}</strong> preview links and never issue live server queries.
              Use <strong>Re-analyze Live</strong> above to paginate the full deck with the active
              engine.
            </span>
          </div>
        ) : liveError ? (
          <div className="mt-4 flex items-start gap-2.5 rounded-lg border border-amber-500/35 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-200">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
            <span>
              <strong>Live Pagination Fallback:</strong> {liveError} Visible counts and graphs
              reflect this preview subset only.
            </span>
          </div>
        ) : liveEligibility.eligible ? (
          <div className="mt-4 flex flex-col gap-2.5 rounded-lg border border-sky-500/35 bg-sky-500/10 px-4 py-2.5 text-xs text-sky-100 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-2.5">
              {liveLoading ? (
                <Loader2 className="mt-0.5 h-4 w-4 shrink-0 animate-spin text-sky-300" />
              ) : (
                <Network className="mt-0.5 h-4 w-4 shrink-0 text-sky-300" />
              )}
              <div>
                <span className="font-semibold text-white">Live Paginated Graph:</span>{" "}
                {liveLoading ? (
                  <span>
                    Fetching server links {pageOffset + 1}–{pageOffset + PAGE_SIZE} of{" "}
                    {index.totalLinks}…
                  </span>
                ) : livePage ? (
                  livePage.total_matching_links === 0 ? (
                    <span>
                      0 matching links on server for the current focus/strategy filters (deck total:{" "}
                      {index.totalLinks}).
                    </span>
                  ) : (
                    <span>
                      Showing{" "}
                      <strong>
                        {pageRangeStart}–{pageRangeEnd}
                      </strong>{" "}
                      of <strong>{livePage.total_matching_links}</strong> matching links (Page{" "}
                      <strong>{currentPage}</strong> of <strong>{totalPages}</strong>
                      {livePage.total_matching_links < index.totalLinks
                        ? ` · ${index.totalLinks} deck total`
                        : ""}
                      ).
                      {hasClientSubFilters && (
                        <span className="text-sky-200">
                          {" "}
                          {filteredLinks.length} on this page match channel/commander/search
                          filters.
                        </span>
                      )}
                    </span>
                  )
                ) : (
                  <span>
                    Preparing live paginated view ({index.totalLinks} total links on server).
                  </span>
                )}
              </div>
            </div>

            <div className="flex shrink-0 items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  setSelectedLink(null);
                  setListLimit(25);
                  setPageOffset((prev) => Math.max(0, prev - PAGE_SIZE));
                }}
                disabled={liveLoading || pageOffset === 0}
                className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-[#0b1019] px-2.5 py-1 text-[11px] font-medium text-slate-200 transition hover:border-sky-400 disabled:cursor-not-allowed disabled:opacity-40"
              >
                <ChevronLeft className="h-3.5 w-3.5" />
                Previous Page
              </button>
              <button
                type="button"
                onClick={() => {
                  setSelectedLink(null);
                  setListLimit(25);
                  setPageOffset((prev) => prev + PAGE_SIZE);
                }}
                disabled={
                  liveLoading ||
                  !livePage ||
                  pageOffset + PAGE_SIZE >= livePage.total_matching_links
                }
                className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-[#0b1019] px-2.5 py-1 text-[11px] font-medium text-slate-200 transition hover:border-sky-400 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Next Page
                <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        ) : index.isTruncated ? (
          <div className="mt-4 flex items-start gap-2.5 rounded-lg border border-amber-500/35 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-200">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
            <span>
              <strong>Partial Graph Preview:</strong> Backend capped the preview at the top{" "}
              <strong>{index.shownLinks}</strong> of <strong>{index.totalLinks}</strong> detected
              mechanical links (commander-adjacent edges prioritized). Visible counts and graphs
              reflect this preview subset only.
            </span>
          </div>
        ) : null}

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
              <div className="flex min-w-0 flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1 font-mono text-[10px] uppercase tracking-wider text-slate-400">
                  <Filter className="h-3 w-3" />
                  Focus &amp; Filters:
                </span>

                <label className="relative flex w-full min-w-0 flex-1 items-center sm:min-w-[180px] sm:max-w-xs">
                  <Search className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-slate-500" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Filter card name or channel..."
                    className="w-full min-w-0 rounded-md border border-slate-700 bg-[#0f1520] py-1.5 pl-8 pr-3 text-xs text-slate-100 placeholder:text-slate-500 focus:border-sky-500/60 focus:outline-none"
                  />
                </label>

                <select
                  aria-label="Select focus card"
                  value={selectedCard ?? ""}
                  onChange={(e) => focusCard(e.target.value || null)}
                  className="w-full min-w-0 max-w-full rounded-md border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500/60 focus:outline-none sm:w-auto sm:max-w-[260px]"
                >
                  <option value="">All Cards (Network Overview)</option>
                  {index.nodes.map((n) => (
                    <option key={n.name} value={n.name}>
                      {n.isCommander ? "★ " : ""}
                      {n.name} ({n.totalPreviewLinks}{" "}
                      {index.isTruncated ? "in preview" : "links"})
                    </option>
                  ))}
                </select>

                <select
                  aria-label="Filter by strategy archetype"
                  value={archetypeFilter}
                  onChange={(e) => changeArchetypeFilter(e.target.value)}
                  className="w-full min-w-0 max-w-full rounded-md border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500/60 focus:outline-none sm:w-auto sm:max-w-[220px]"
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
                  className="w-full min-w-0 max-w-full rounded-md border border-slate-700 bg-[#0f1520] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500/60 focus:outline-none sm:w-auto sm:max-w-[220px]"
                >
                  <option value="all">All Channels</option>
                  {availableChannels.map((ch) => (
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
            <span className="font-mono text-[10px] text-slate-400">
              {livePage
                ? `${matchingServerChainCount}${livePage.chains_truncated ? "+" : ""} chains · Not confirmed combos`
                : "Not confirmed combos"}
            </span>
          </div>

          {livePage?.chains_truncated && (
            <p className="mt-3 rounded border border-amber-500/30 bg-amber-500/10 px-3 py-1.5 text-[11px] text-amber-200">
              Server capped cross-page 2-hop chains at 200 for this page. Filter by card or strategy
              for narrower chains.
            </p>
          )}

          {displayedChains.length === 0 ? (
            <p className="mt-3 text-xs text-slate-400">
              No 3-card directed mechanical chains (A → B → C) found within the current{" "}
              {livePage ? "page and cross-page links" : "preview links"}.
            </p>
          ) : (
            <div className="mt-3 space-y-2">
              {displayedChains.slice(0, 8).map((chain, idx) => (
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
                    —{chain.firstChannelLabel}→
                  </span>
                  <button
                    type="button"
                    onClick={() => onInspectCard(chain.bridge)}
                    className="rounded border border-amber-500/30 bg-amber-500/10 px-1.5 py-0.5 text-[11px] text-amber-200 hover:border-amber-400"
                  >
                    {chain.bridge}
                  </button>
                  <span className="font-mono text-[10px] text-slate-400">
                    —{chain.secondChannelLabel}→
                  </span>
                  <button
                    type="button"
                    onClick={() => onInspectCard(chain.third)}
                    className="rounded border border-emerald-500/30 bg-emerald-500/10 px-1.5 py-0.5 text-[11px] text-emerald-200 hover:border-emerald-400"
                  >
                    {chain.third}
                  </button>
                  <span className="ml-auto rounded border border-slate-800 bg-slate-900 px-1.5 py-0.5 font-mono text-[9px] text-slate-400">
                    Potential 2-hop chain
                  </span>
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
