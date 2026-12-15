import { Grid2X2, List, RefreshCw, Search } from "lucide-react";
import { useCallback, useMemo, useState } from "react";

import {
  type DeckRoleGroupKey,
  classifyDecklistGroup,
  getCardImageUrl,
  hasDoubleFacedImages,
} from "../lib/cards";
import type { CardScoreBreakdown, ResolvedDeckCard } from "../types/api";

interface DecklistExplorerProps {
  commanders: ResolvedDeckCard[];
  mainboard: ResolvedDeckCard[];
  cardBreakdowns: CardScoreBreakdown[];
  comboCardNames?: string[];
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

type CardFilterMode = "all" | "anti_synergy" | "synergy" | "dfc";

export function DecklistExplorer({
  commanders,
  mainboard,
  cardBreakdowns,
  comboCardNames = [],
  onInspectCard,
}: DecklistExplorerProps) {
  const [viewMode, setViewMode] = useState<"grid" | "grouped">("grid");
  const [filterMode, setFilterMode] = useState<CardFilterMode>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [flippedCards, setFlippedCards] = useState<Record<string, boolean>>({});
  const [hoveredKey, setHoveredKey] = useState<string | null>(null);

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

  const qLower = searchQuery.trim().toLowerCase();
  const filteredCards = useMemo(
    () =>
      allCards.filter((card) => {
        const bd = getBreakdown(card);
        if (filterMode === "anti_synergy" && bd?.lens_role !== "anti_synergy") return false;
        if (
          filterMode === "synergy" &&
          !(bd && ["enabler", "payoff", "multiplier"].includes(bd.lens_role))
        ) {
          return false;
        }
        if (filterMode === "dfc" && !hasDoubleFacedImages(card)) return false;

        if (!qLower) return true;
        const displayName = (card.name ?? card.input_name).toLowerCase();
        const typeLine = card.type_line.toLowerCase();
        const tags = card.oracle_tags.join(" ").toLowerCase();
        return displayName.includes(qLower) || typeLine.includes(qLower) || tags.includes(qLower);
      }),
    [allCards, filterMode, getBreakdown, qLower],
  );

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

  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5 sm:p-6">
      <div className="flex flex-col gap-3 border-b border-slate-800/80 pb-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-amber-400">
            Interactive 100-Card Explorer
          </p>
          <h3 className="mt-0.5 text-base font-semibold text-white">
            Decklist ({filteredCards.reduce((acc, c) => acc + c.quantity, 0)} shown)
          </h3>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <label className="relative flex items-center">
            <Search className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-slate-500" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter name, type, or tag..."
              className="w-48 rounded-lg border border-slate-700/80 bg-[#080c12] py-1.5 pl-8 pr-3 text-xs text-slate-100 placeholder:text-slate-500 focus:border-amber-500/60 focus:outline-none sm:w-56"
            />
          </label>

          <div className="inline-flex rounded-lg border border-slate-800 bg-[#080c12] p-0.5 text-xs">
            {(
              [
                { id: "all", label: "All" },
                { id: "synergy", label: "Synergy" },
                { id: "anti_synergy", label: "Anti-Synergy" },
                { id: "dfc", label: "DFCs" },
              ] as const
            ).map((chip) => (
              <button
                key={chip.id}
                type="button"
                onClick={() => setFilterMode(chip.id)}
                className={`rounded-md px-2.5 py-1 transition ${
                  filterMode === chip.id
                    ? "bg-slate-800 text-white"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {chip.label}
              </button>
            ))}
          </div>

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

                  {bd?.lens_role === "anti_synergy" ? (
                    <span className="absolute bottom-2 left-2 rounded border border-rose-500/70 bg-rose-950/90 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-rose-200">
                      Anti-Synergy
                    </span>
                  ) : isComboCard(card) ? (
                    <span className="absolute bottom-2 left-2 rounded border border-sky-400/60 bg-sky-950/90 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-sky-200">
                      Combo
                    </span>
                  ) : null}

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
