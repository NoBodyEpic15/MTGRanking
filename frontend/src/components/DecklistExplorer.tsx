import { Grid2X2, List, RefreshCw, Search, X } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";

import {
  type DeckRoleGroupKey,
  type DecklistCmcFilter,
  type DecklistFilterMode,
  classifyDecklistGroup,
  filterDecklistCards,
  getCardImageUrl,
  hasDoubleFacedImages,
} from "../lib/cards";
import type { CardScoreBreakdown, ResolvedDeckCard } from "../types/api";

interface DecklistExplorerProps {
  commanders: ResolvedDeckCard[];
  mainboard: ResolvedDeckCard[];
  cardBreakdowns: CardScoreBreakdown[];
  comboCardNames?: string[];
  gameChangerNames?: string[];
  skippedCardNames?: string[];
  initialFilterOverride?: { mode: DecklistFilterMode; nonce: number } | null;
  onInspectCard?: (cardName: string) => void;
}

const ROLE_GROUP_ORDER: DeckRoleGroupKey[] = [
  "Commander",
  "Combos",
  "Ramp & Fast Mana",
  "Card Draw & Tutors",
  "Interaction & Protection",
  "Synergy & Payoffs",
  "Spells & Utilities",
  "Lands",
];

const CMC_FILTER_OPTIONS: ReadonlyArray<{ id: DecklistCmcFilter; label: string }> = [
  { id: "all", label: "All MV" },
  { id: "0-1", label: "0–1" },
  { id: "2", label: "2" },
  { id: "3", label: "3" },
  { id: "4", label: "4" },
  { id: "5", label: "5" },
  { id: "6+", label: "6+" },
  { id: "lands", label: "Lands" },
];

export function DecklistExplorer({
  commanders,
  mainboard,
  cardBreakdowns,
  comboCardNames = [],
  gameChangerNames = [],
  skippedCardNames = [],
  initialFilterOverride = null,
  onInspectCard,
}: DecklistExplorerProps) {
  const [viewMode, setViewMode] = useState<"grid" | "grouped">("grid");
  const [filterMode, setFilterMode] = useState<DecklistFilterMode>("all");
  const [cmcFilter, setCmcFilter] = useState<DecklistCmcFilter>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [flippedCards, setFlippedCards] = useState<Record<string, boolean>>({});
  const [hoveredKey, setHoveredKey] = useState<string | null>(null);

  useEffect(() => {
    if (!initialFilterOverride) return;
    setFilterMode(initialFilterOverride.mode);
    setCmcFilter("all");
    setSearchQuery("");
  }, [initialFilterOverride]);

  const breakdownByKey = useMemo(() => {
    const map = new Map<string, CardScoreBreakdown>();
    for (const b of cardBreakdowns) {
      map.set(`${b.section}:${b.name.toLowerCase()}`, b);
      map.set(b.name.toLowerCase(), b);
    }
    return map;
  }, [cardBreakdowns]);

  const comboNameSet = useMemo(
    () => new Set(comboCardNames.map((n) => n.toLowerCase())),
    [comboCardNames],
  );

  const gameChangerSet = useMemo(
    () => new Set(gameChangerNames.map((n) => n.toLowerCase())),
    [gameChangerNames],
  );

  const skippedNameSet = useMemo(
    () => new Set(skippedCardNames.map((n) => n.toLowerCase())),
    [skippedCardNames],
  );

  const allCards = useMemo(() => [...commanders, ...mainboard], [commanders, mainboard]);

  function cardKey(card: ResolvedDeckCard): string {
    return `${card.section}:${(card.name ?? card.input_name).toLowerCase()}`;
  }

  const isComboCard = useCallback(
    (card: ResolvedDeckCard): boolean => {
      if (card.section === "commander") return false;
      const cname = (card.name ?? card.input_name).toLowerCase();
      const front = card.front_face_name?.toLowerCase();
      return comboNameSet.has(cname) || (front ? comboNameSet.has(front) : false);
    },
    [comboNameSet],
  );

  const isGameChanger = useCallback(
    (card: ResolvedDeckCard): boolean => {
      const cname = (card.name ?? card.input_name).toLowerCase();
      const front = card.front_face_name?.toLowerCase();
      return gameChangerSet.has(cname) || (front ? gameChangerSet.has(front) : false);
    },
    [gameChangerSet],
  );

  const isUnresolvedCard = useCallback(
    (card: ResolvedDeckCard): boolean => {
      if (!card.resolved) return true;
      const cname = (card.name ?? card.input_name).toLowerCase();
      const inputLower = card.input_name.toLowerCase();
      return skippedNameSet.has(cname) || skippedNameSet.has(inputLower);
    },
    [skippedNameSet],
  );

  const getBreakdown = useCallback(
    (card: ResolvedDeckCard): CardScoreBreakdown | undefined => {
      const cname = (card.name ?? card.input_name).toLowerCase();
      return breakdownByKey.get(`${card.section}:${cname}`) ?? breakdownByKey.get(cname);
    },
    [breakdownByKey],
  );

  function toggleFlip(key: string) {
    setFlippedCards((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  const chipCounts = useMemo(() => {
    let combos = 0;
    let gameChangers = 0;
    let unresolved = 0;
    for (const card of allCards) {
      if (isComboCard(card)) combos += 1;
      if (isGameChanger(card)) gameChangers += 1;
      if (isUnresolvedCard(card)) unresolved += 1;
    }
    return { combos, gameChangers, unresolved };
  }, [allCards, isComboCard, isGameChanger, isUnresolvedCard]);

  const filteredCards = useMemo(
    () =>
      filterDecklistCards(allCards, {
        filterMode,
        cmcFilter,
        searchQuery,
        getBreakdown,
        isComboCard,
        isGameChanger,
        isUnresolvedCard,
      }),
    [allCards, cmcFilter, filterMode, getBreakdown, isComboCard, isGameChanger, isUnresolvedCard, searchQuery],
  );

  const hasActiveFilters = Boolean(
    filterMode !== "all" || cmcFilter !== "all" || searchQuery.trim(),
  );

  function resetFilters() {
    setFilterMode("all");
    setCmcFilter("all");
    setSearchQuery("");
  }

  const groupedCards = useMemo(() => {
    const groups = new Map<DeckRoleGroupKey, ResolvedDeckCard[]>();
    for (const g of ROLE_GROUP_ORDER) groups.set(g, []);
    for (const card of filteredCards) {
      const group = classifyDecklistGroup(card, getBreakdown(card), isComboCard(card));
      groups.get(group)?.push(card);
    }
    return groups;
  }, [filteredCards, getBreakdown, isComboCard]);

  const hoveredCard = hoveredKey
    ? allCards.find((c) => cardKey(c) === hoveredKey) ?? null
    : null;
  const hoveredFace = hoveredCard && flippedCards[cardKey(hoveredCard)] ? 1 : 0;
  const hoveredImg = hoveredCard ? getCardImageUrl(hoveredCard, hoveredFace, "normal") : null;
  const hoveredBreakdown = hoveredCard ? getBreakdown(hoveredCard) : undefined;

  const filterChips: ReadonlyArray<{ id: DecklistFilterMode; label: string }> = [
    { id: "all", label: "All" },
    { id: "synergy", label: "Synergy" },
    { id: "anti_synergy", label: "Anti-Synergy" },
    { id: "combos", label: `Combos (${chipCounts.combos})` },
    { id: "game_changers", label: `Game Changers (${chipCounts.gameChangers})` },
    { id: "dfc", label: "DFCs" },
    ...(chipCounts.unresolved > 0
      ? [{ id: "unresolved" as const, label: `Unresolved (${chipCounts.unresolved})` }]
      : []),
  ];

  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5 sm:p-6">
      <div className="flex flex-col gap-3 border-b border-slate-800/80 pb-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-amber-400">
              Interactive 100-Card Explorer
            </p>
            <h3 className="mt-0.5 text-base font-semibold text-white">
              Decklist ({filteredCards.reduce((acc, c) => acc + c.quantity, 0)} shown)
            </h3>
          </div>

          <div className="flex min-w-0 flex-wrap items-center gap-2.5">
            <label className="relative flex w-full min-w-0 flex-1 items-center sm:w-auto sm:flex-initial">
              <Search className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-slate-500" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Filter name, type, or tag..."
                className="w-full min-w-0 rounded-lg border border-slate-700/80 bg-[#080c12] py-1.5 pl-8 pr-3 text-xs text-slate-100 placeholder:text-slate-500 focus:border-amber-500/60 focus:outline-none sm:w-56"
              />
            </label>

            <div className="inline-flex rounded-lg border border-slate-800 bg-[#080c12] p-0.5">
              <button
                type="button"
                onClick={() => setViewMode("grouped")}
                className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs transition ${
                  viewMode === "grouped"
                    ? "bg-amber-500/15 text-amber-300"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <List className="h-3.5 w-3.5" />
                Roles
              </button>
              <button
                type="button"
                onClick={() => setViewMode("grid")}
                className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs transition ${
                  viewMode === "grid"
                    ? "bg-amber-500/15 text-amber-300"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <Grid2X2 className="h-3.5 w-3.5" />
                Visual Grid
              </button>
            </div>
          </div>
        </div>

        {/* Category Filter Chips + Mana Value Buckets */}
        <div className="flex min-w-0 flex-wrap items-center gap-2">
          <div className="flex min-w-0 flex-wrap gap-1 rounded-lg border border-slate-800 bg-[#080c12] p-1 text-xs">
            {filterChips.map((chip) => (
              <button
                key={chip.id}
                type="button"
                onClick={() => setFilterMode(chip.id)}
                className={`rounded-md px-2.5 py-1 transition ${
                  filterMode === chip.id
                    ? chip.id === "game_changers"
                      ? "bg-amber-500/20 text-amber-200 ring-1 ring-amber-500/40"
                      : chip.id === "unresolved"
                        ? "bg-rose-500/20 text-rose-200 ring-1 ring-rose-500/40"
                        : "bg-slate-800 text-white"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {chip.label}
              </button>
            ))}
          </div>

          <div className="flex min-w-0 flex-wrap gap-1 rounded-lg border border-slate-800 bg-[#080c12] p-1 font-mono text-[11px]">
            {CMC_FILTER_OPTIONS.map((bucket) => (
              <button
                key={bucket.id}
                type="button"
                onClick={() => setCmcFilter(bucket.id)}
                className={`rounded-md px-2 py-1 transition ${
                  cmcFilter === bucket.id
                    ? "bg-sky-500/20 text-sky-200 ring-1 ring-sky-500/35"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {bucket.label}
              </button>
            ))}
          </div>

          {hasActiveFilters && (
            <button
              type="button"
              onClick={resetFilters}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-[#080c12] px-2.5 py-1.5 text-xs text-slate-300 transition hover:border-amber-400 hover:text-amber-300"
            >
              <X className="h-3 w-3" />
              Reset filters
            </button>
          )}
        </div>
      </div>

      {filteredCards.length === 0 ? (
        <div className="mt-4 rounded-lg border border-slate-800 bg-[#0b1019] p-8 text-center text-xs text-slate-400">
          No cards match the active search or filter.
        </div>
      ) : viewMode === "grid" ? (
        <div className="mt-4 grid grid-cols-2 gap-3.5 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6">
          {filteredCards.map((card) => {
            const key = cardKey(card);
            const isDfc = hasDoubleFacedImages(card);
            const faceIndex = flippedCards[key] ? 1 : 0;
            const img = getCardImageUrl(card, faceIndex, "normal");
            const bd = getBreakdown(card);
            const displayName = card.name ?? card.input_name;

            return (
              <div
                key={key}
                role={onInspectCard ? "button" : undefined}
                tabIndex={onInspectCard ? 0 : undefined}
                onClick={() => onInspectCard?.(displayName)}
                onKeyDown={(e) => {
                  if (onInspectCard && (e.key === "Enter" || e.key === " ")) {
                    e.preventDefault();
                    onInspectCard(displayName);
                  }
                }}
                onMouseEnter={() => setHoveredKey(key)}
                onMouseLeave={() => setHoveredKey((cur) => (cur === key ? null : cur))}
                className={`group relative flex flex-col overflow-hidden rounded-lg border border-slate-800 bg-[#0b1019] transition duration-200 hover:z-10 hover:scale-[1.03] hover:border-amber-500/50 hover:shadow-xl ${
                  onInspectCard ? "cursor-pointer" : ""
                }`}
              >
                <div className="relative aspect-[5/7] w-full overflow-hidden bg-slate-900">
                  {img ? (
                    <img
                      src={img}
                      alt={displayName}
                      loading="lazy"
                      className="h-full w-full object-cover"
                    />
                  ) : (
                    <div className="flex h-full items-center justify-center p-3 text-center text-xs text-slate-400">
                      {displayName}
                    </div>
                  )}

                  {card.quantity > 1 && (
                    <span className="absolute left-2 top-2 rounded border border-slate-600/80 bg-black/80 px-1.5 py-0.5 font-mono text-[11px] font-bold text-white">
                      {card.quantity}x
                    </span>
                  )}

                  {card.section === "commander" && (
                    <span className="absolute right-2 top-2 rounded border border-amber-400/60 bg-amber-500/90 px-1.5 py-0.5 font-mono text-[10px] font-bold text-slate-950">
                      CMD
                    </span>
                  )}

                  {(bd?.lens_role === "anti_synergy" ||
                    isComboCard(card) ||
                    isGameChanger(card)) && (
                    <div className="absolute bottom-2 left-2 flex flex-wrap gap-1">
                      {bd?.lens_role === "anti_synergy" && (
                        <span className="rounded border border-rose-500/70 bg-rose-950/90 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-rose-200">
                          Anti-Synergy
                        </span>
                      )}
                      {isComboCard(card) && (
                        <span className="rounded border border-sky-400/60 bg-sky-950/90 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-sky-200">
                          Combo
                        </span>
                      )}
                      {isGameChanger(card) && (
                        <span className="rounded border border-amber-400/60 bg-amber-950/90 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-amber-200">
                          GC
                        </span>
                      )}
                    </div>
                  )}

                  {isDfc && (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        toggleFlip(key);
                      }}
                      onKeyDown={(e) => e.stopPropagation()}
                      title="Flip double-faced card"
                      aria-label={`Flip ${displayName}`}
                      className="absolute bottom-2 right-2 flex h-7 w-7 items-center justify-center rounded-full border border-slate-500/70 bg-black/80 text-slate-100 transition hover:border-amber-400 hover:text-amber-300"
                    >
                      <RefreshCw className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>

                <div className="flex items-center justify-between gap-1.5 border-t border-slate-800/80 px-2.5 py-1.5 text-[11px]">
                  <span className="truncate font-medium text-slate-200">{displayName}</span>
                  {bd && bd.effective_cmc < bd.raw_cmc ? (
                    <span className="shrink-0 font-mono text-[10px] text-emerald-300">
                      {bd.raw_cmc.toFixed(0)}-&gt;{bd.effective_cmc.toFixed(1)}
                    </span>
                  ) : (
                    <span className="shrink-0 font-mono text-[10px] text-slate-500">
                      {card.cmc.toFixed(0)}
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <div className="mt-4 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {ROLE_GROUP_ORDER.map((groupName) => {
            const cards = groupedCards.get(groupName) ?? [];
            if (cards.length === 0) return null;
            const totalInGroup = cards.reduce((acc, c) => acc + c.quantity, 0);

            return (
              <div
                key={groupName}
                className="rounded-lg border border-slate-800 bg-[#0b1019] p-3.5"
              >
                <div className="mb-2.5 flex items-center justify-between border-b border-slate-800/80 pb-2">
                  <h4 className="font-mono text-xs font-semibold uppercase tracking-wider text-slate-200">
                    {groupName}
                  </h4>
                  <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[11px] text-slate-300">
                    {totalInGroup}
                  </span>
                </div>

                <ul className="space-y-1">
                  {cards.map((card) => {
                    const key = cardKey(card);
                    const bd = getBreakdown(card);
                    const isDfc = hasDoubleFacedImages(card);
                    const displayName = card.name ?? card.input_name;
                    return (
                      <li
                        key={key}
                        role={onInspectCard ? "button" : undefined}
                        tabIndex={onInspectCard ? 0 : undefined}
                        onClick={() => onInspectCard?.(displayName)}
                        onKeyDown={(e) => {
                          if (onInspectCard && (e.key === "Enter" || e.key === " ")) {
                            e.preventDefault();
                            onInspectCard(displayName);
                          }
                        }}
                        onMouseEnter={() => setHoveredKey(key)}
                        onMouseLeave={() => setHoveredKey((cur) => (cur === key ? null : cur))}
                        className={`flex items-center justify-between gap-2 rounded px-2 py-1 text-xs transition hover:bg-slate-800/60 ${
                          onInspectCard ? "cursor-pointer" : ""
                        }`}
                      >
                        <div className="flex min-w-0 items-center gap-1.5">
                          <span className="w-5 shrink-0 font-mono text-slate-400">
                            {card.quantity}x
                          </span>
                          <span
                            className={`truncate ${
                              bd?.lens_role === "anti_synergy"
                                ? "text-rose-300"
                                : bd?.lens_role === "payoff" || bd?.lens_role === "enabler"
                                  ? "text-sky-200"
                                  : "text-slate-200"
                            }`}
                          >
                            {displayName}
                          </span>
                          {isDfc && (
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                toggleFlip(key);
                              }}
                              onKeyDown={(e) => e.stopPropagation()}
                              title="Flip DFC preview"
                              aria-label={`Flip ${displayName}`}
                              className="shrink-0 text-slate-400 hover:text-amber-300"
                            >
                              <RefreshCw className="h-3 w-3" />
                            </button>
                          )}
                        </div>

                        <div className="flex shrink-0 items-center gap-2 font-mono text-[10px]">
                          {isGameChanger(card) && (
                            <span className="rounded border border-amber-500/35 bg-amber-500/15 px-1 py-0.5 text-amber-200">
                              GC
                            </span>
                          )}
                          {isComboCard(card) && (
                            <span className="rounded bg-sky-500/15 px-1 py-0.5 text-sky-300">
                              combo
                            </span>
                          )}
                          {bd?.lens_role && bd.lens_role !== "neutral" && (
                            <span
                              className={`rounded px-1 py-0.5 ${
                                bd.lens_role === "anti_synergy"
                                  ? "bg-rose-500/15 text-rose-300"
                                  : "bg-emerald-500/12 text-emerald-300"
                              }`}
                            >
                              {bd.lens_role}
                            </span>
                          )}
                          <span className="text-slate-400">
                            {bd && bd.effective_cmc < bd.raw_cmc
                              ? `${bd.raw_cmc.toFixed(0)}->${bd.effective_cmc.toFixed(1)}`
                              : card.mana_cost || `${card.cmc.toFixed(0)}`}
                          </span>
                        </div>
                      </li>
                    );
                  })}
                </ul>
              </div>
            );
          })}
        </div>
      )}

      {/* Non-blocking Floating Hover Preview */}
      {hoveredCard && hoveredImg && (
        <div className="pointer-events-none fixed bottom-5 right-5 z-40 hidden w-64 overflow-hidden rounded-xl border border-slate-700 bg-[#0b1019]/95 p-2 shadow-2xl backdrop-blur md:block">
          <img
            src={hoveredImg}
            alt={hoveredCard.name ?? hoveredCard.input_name}
            className="w-full rounded-lg object-cover"
          />
          <div className="mt-2 px-1 pb-1 text-xs">
            <p className="font-semibold text-white">
              {hoveredCard.name ?? hoveredCard.input_name}
            </p>
            {hoveredBreakdown && (
              <p className="mt-0.5 font-mono text-[11px] text-slate-400">
                Quality {hoveredBreakdown.quality_score.toFixed(1)} · Synergy{" "}
                {hoveredBreakdown.synergy_delta >= 0
                  ? `+${hoveredBreakdown.synergy_delta.toFixed(1)}`
                  : hoveredBreakdown.synergy_delta.toFixed(1)}
              </p>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
