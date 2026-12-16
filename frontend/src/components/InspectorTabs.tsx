import {
  AlertTriangle,
  ChevronDown,
  ChevronRight,
  Crown,
  Lightbulb,
  Sparkles,
  Swords,
  Wrench,
} from "lucide-react";
import { useState } from "react";

import { getCardImageUrl } from "../lib/cards";
import type {
  CardScoreBreakdown,
  ComboEntry,
  ComboLookupResponse,
  DeckLensEvaluation,
  ImprovementSuggestion,
  OfficialBracketReport,
  ResolvedDeckCard,
} from "../types/api";

interface InspectorTabsProps {
  combos: ComboLookupResponse;
  comboWarning: string | null;
  allCards: ResolvedDeckCard[];
  lensEvaluation: DeckLensEvaluation;
  antiSynergies: CardScoreBreakdown[];
  topSynergyCards: CardScoreBreakdown[];
  improvements: ImprovementSuggestion[];
  officialBracket: OfficialBracketReport;
  onInspectCard?: (cardName: string) => void;
}

type InspectorTabKey = "combos" | "synergy" | "improvements";
type ComboFilterKey = "all" | "2" | "3" | "4+" | "near";

export function InspectorTabs({
  combos,
  comboWarning,
  allCards,
  lensEvaluation,
  antiSynergies,
  topSynergyCards,
  improvements,
  officialBracket,
  onInspectCard,
}: InspectorTabsProps) {
  const [activeTab, setActiveTab] = useState<InspectorTabKey>("combos");
  const [comboFilter, setComboFilter] = useState<ComboFilterKey>("all");
  const [commanderOnly, setCommanderOnly] = useState(false);
  const [expandedComboIds, setExpandedComboIds] = useState<Record<string, boolean>>({});

  const imageByNormalizedName = new Map<string, string>();
  for (const card of allCards) {
    const img = getCardImageUrl(card, 0, "small");
    if (img) {
      if (card.name) imageByNormalizedName.set(card.name.toLowerCase(), img);
      if (card.front_face_name) {
        imageByNormalizedName.set(card.front_face_name.toLowerCase(), img);
      }
      imageByNormalizedName.set(card.input_name.toLowerCase(), img);
    }
  }

  function toggleCombo(id: string) {
    setExpandedComboIds((prev) => ({ ...prev, [id]: !prev[id] }));
  }

  const taggedCombos: Array<{ bucket: Exclude<ComboFilterKey, "all">; entry: ComboEntry }> = [
    ...combos.two_card_combos.map((entry) => ({ bucket: "2" as const, entry })),
    ...combos.three_card_combos.map((entry) => ({ bucket: "3" as const, entry })),
    ...combos.four_plus_card_combos.map((entry) => ({ bucket: "4+" as const, entry })),
    ...combos.near_combos.map((entry) => ({ bucket: "near" as const, entry })),
  ];

  const filteredCombos = taggedCombos.filter(({ bucket, entry }) => {
    if (comboFilter !== "all" && bucket !== comboFilter) return false;
    if (commanderOnly && !entry.uses_commander) return false;
    return true;
  });

  const comboLookupUnavailable = Boolean(comboWarning);

  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5 sm:p-6">
      <div className="flex flex-col gap-3 border-b border-slate-800/80 pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-amber-400">
            Combos &amp; Upgrades
          </p>
          <h3 className="mt-0.5 text-base font-semibold text-white">
            Combos, Key Synergy Roles &amp; Improvement Ideas
          </h3>
        </div>

        <div className="flex flex-wrap gap-1.5 rounded-lg border border-slate-800 bg-[#080c12] p-1">
          <button
            type="button"
            onClick={() => setActiveTab("combos")}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
              activeTab === "combos"
                ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            <Swords className="h-3.5 w-3.5" />
            Combos
            <span
              className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${
                comboLookupUnavailable && combos.total_exact_combos === 0
                  ? "bg-amber-500/20 text-amber-300"
                  : "bg-slate-800"
              }`}
            >
              {comboLookupUnavailable && combos.total_exact_combos === 0
                ? "N/A"
                : combos.total_exact_combos}
            </span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab("synergy")}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
              activeTab === "synergy"
                ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            <Sparkles className="h-3.5 w-3.5" />
            Roles &amp; Cuts
            {antiSynergies.length > 0 && (
              <span className="rounded bg-rose-500/20 px-1.5 py-0.5 font-mono text-[10px] text-rose-300">
                {antiSynergies.length} flag{antiSynergies.length === 1 ? "" : "s"}
              </span>
            )}
          </button>

          <button
            type="button"
            onClick={() => setActiveTab("improvements")}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
              activeTab === "improvements"
                ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            <Wrench className="h-3.5 w-3.5" />
            Suggestions
            <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px]">
              {improvements.length}
            </span>
          </button>
        </div>
      </div>

      {/* TAB 1: COMBOS */}
      {activeTab === "combos" && (
        <div className="mt-4 space-y-4">
          {comboWarning && (
            <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/35 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{comboWarning}</span>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-1.5">
              {(
                [
                  { id: "all", label: "All", count: taggedCombos.length },
                  { id: "2", label: "2-Card", count: combos.two_card_combos.length },
                  { id: "3", label: "3-Card", count: combos.three_card_combos.length },
                  { id: "4+", label: "4+-Card", count: combos.four_plus_card_combos.length },
                  { id: "near", label: "Near-Combos", count: combos.near_combos.length },
                ] as const
              ).map((chip) => (
                <button
                  key={chip.id}
                  type="button"
                  onClick={() => setComboFilter(chip.id)}
                  className={`rounded-md border px-2.5 py-1 text-xs transition ${
                    comboFilter === chip.id
                      ? "border-sky-500/45 bg-sky-500/15 text-sky-300"
                      : "border-slate-800 bg-[#0b1019] text-slate-400 hover:text-slate-200"
                  }`}
                >
                  {chip.label}{" "}
                  <span className="font-mono text-[11px] opacity-80">{chip.count}</span>
                </button>
              ))}
            </div>

            <div className="flex items-center gap-3 text-xs">
              <label className="flex cursor-pointer items-center gap-2 text-slate-300">
                <input
                  type="checkbox"
                  checked={commanderOnly}
                  onChange={(e) => setCommanderOnly(e.target.checked)}
                  className="rounded border-slate-700 bg-slate-900 accent-amber-500"
                />
                Uses Commander ({combos.commander_combo_count})
              </label>
              <span
                className={`rounded border px-2 py-0.5 font-mono text-[10px] ${
                  comboLookupUnavailable
                    ? "border-amber-500/40 bg-amber-500/10 text-amber-300"
                    : "border-slate-800 bg-[#0b1019] text-slate-400"
                }`}
              >
                {comboLookupUnavailable
                  ? "Lookup Unavailable"
                  : combos.cached
                    ? "Cache Hit"
                    : "Live Spellbook"}
              </span>
            </div>
          </div>

          {filteredCombos.length === 0 ? (
            <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-6 text-center text-xs text-slate-400">
              {comboLookupUnavailable
                ? "Commander Spellbook lookup unavailable — combo coverage is unknown."
                : "No combos match the current filter."}
            </div>
          ) : (
            <div className="space-y-2.5">
              {filteredCombos.slice(0, 30).map(({ bucket, entry }) => {
                const isOpen = Boolean(expandedComboIds[entry.id]);
                const isNear = bucket === "near";
                return (
                  <div
                    key={`${bucket}-${entry.id}`}
                    className="overflow-hidden rounded-lg border border-slate-800 bg-[#0b1019]"
                  >
                    <button
                      type="button"
                      onClick={() => toggleCombo(entry.id)}
                      className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left transition hover:bg-slate-800/30"
                    >
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={`rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold ${
                              isNear
                                ? "border-slate-700 bg-slate-800 text-slate-300"
                                : bucket === "2"
                                  ? "border-rose-500/40 bg-rose-500/12 text-rose-300"
                                  : "border-sky-500/40 bg-sky-500/12 text-sky-300"
                            }`}
                          >
                            {isNear ? "NEAR COMBO" : `${entry.piece_count}-CARD`}
                          </span>

                          {entry.uses_commander && (
                            <span className="inline-flex items-center gap-1 rounded border border-amber-500/40 bg-amber-500/12 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-amber-300">
                              <Crown className="h-3 w-3" />
                              Uses Commander
                            </span>
                          )}

                          {entry.mana_needed && (
                            <span className="font-mono text-[11px] text-slate-400">
                              {entry.mana_needed}
                            </span>
                          )}
                        </div>

                        <p className="mt-1.5 text-sm font-medium text-slate-100">
                          {entry.pieces.map((p) => p.name).join(" + ")}
                        </p>

                        {entry.missing_cards.length > 0 && (
                          <p className="mt-0.5 text-xs text-amber-300/90">
                            Missing 1 card: {entry.missing_cards.join(", ")}
                          </p>
                        )}
                      </div>

                      {isOpen ? (
                        <ChevronDown className="h-4 w-4 shrink-0 text-slate-400" />
                      ) : (
                        <ChevronRight className="h-4 w-4 shrink-0 text-slate-400" />
                      )}
                    </button>

                    {isOpen && (
                      <div className="space-y-3 border-t border-slate-800/80 bg-[#080c12]/60 px-4 py-3.5 text-xs">
                        <div className="flex flex-wrap gap-3">
                          {entry.pieces.map((piece) => {
                            const thumb =
                              piece.image_uri ??
                              imageByNormalizedName.get(piece.name.toLowerCase()) ??
                              null;
                            return (
                              <button
                                key={piece.name}
                                type="button"
                                onClick={() => onInspectCard?.(piece.name)}
                                className={`flex items-center gap-2 rounded-lg border p-2 text-left transition hover:border-amber-400 ${
                                  piece.is_in_deck
                                    ? "border-slate-700/80 bg-[#0f1520]"
                                    : "border-amber-500/40 border-dashed bg-amber-500/5"
                                }`}
                              >
                                {thumb && (
                                  <img
                                    src={thumb}
                                    alt={piece.name}
                                    loading="lazy"
                                    className="h-14 w-10 rounded object-cover"
                                  />
                                )}
                                <div>
                                  <p className="font-medium text-slate-100">{piece.name}</p>
                                  <p className="text-[10px] text-slate-400">
                                    {piece.is_commander
                                      ? "Commander"
                                      : piece.is_in_deck
                                        ? "In Deck"
                                        : "Not in Deck"}
                                  </p>
                                </div>
                              </button>
                            );
                          })}
                        </div>

                        {entry.produces.length > 0 && (
                          <div>
                            <span className="font-mono text-[10px] uppercase tracking-wider text-slate-400">
                              Produces:
                            </span>
                            <div className="mt-1 flex flex-wrap gap-1.5">
                              {entry.produces.map((res) => (
                                <span
                                  key={res}
                                  className="rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] text-emerald-300"
                                >
                                  {res}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}

                        {entry.prerequisites.length > 0 && (
                          <div className="text-slate-300">
                            <span className="font-mono text-[10px] uppercase tracking-wider text-slate-400">
                              Prerequisites:{" "}
                            </span>
                            {entry.prerequisites.join(" · ")}
                          </div>
                        )}

                        {entry.description && (
                          <p className="whitespace-pre-line leading-relaxed text-slate-300">
                            {entry.description}
                          </p>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: SYNERGY & ANTI-SYNERGY */}
      {activeTab === "synergy" && (
        <div className="mt-4 space-y-5">
          {antiSynergies.length > 0 && (
            <div className="rounded-lg border border-rose-500/40 bg-rose-500/8 p-4">
              <div className="flex items-center gap-2 text-rose-300">
                <AlertTriangle className="h-4 w-4" />
                <h4 className="text-sm font-semibold">
                  Anti-Synergy Warnings ({antiSynergies.length})
                </h4>
              </div>
              <div className="mt-3 space-y-2">
                {antiSynergies.map((card) => (
                  <button
                    key={card.name}
                    type="button"
                    onClick={() => onInspectCard?.(card.name)}
                    className="flex w-full flex-col justify-between gap-2 rounded-lg border border-rose-500/25 bg-[#0b1019] px-3.5 py-2.5 text-left text-xs transition hover:border-rose-400 sm:flex-row sm:items-center"
                  >
                    <div>
                      <p className="font-semibold text-rose-200">{card.name}</p>
                      <p className="mt-0.5 text-slate-300">
                        {card.anti_synergy_reason ?? "Conflicts with active Commander Lens rules."}
                      </p>
                    </div>
                    <span className="shrink-0 self-start rounded border border-rose-500/40 bg-rose-500/10 px-2 py-0.5 font-mono text-[11px] font-semibold text-rose-300 sm:self-center">
                      {card.synergy_delta.toFixed(1)} delta
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="grid gap-3 md:grid-cols-3">
            <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-4">
              <p className="font-mono text-[11px] uppercase tracking-wider text-sky-400">
                Enablers ({lensEvaluation.enablers.length})
              </p>
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                {lensEvaluation.enablers.length === 0 ? (
                  <span className="text-xs text-slate-500">None classified by active lens.</span>
                ) : (
                  lensEvaluation.enablers.map((name) => (
                    <button
                      key={name}
                      type="button"
                      onClick={() => onInspectCard?.(name)}
                      className="rounded border border-sky-500/30 bg-sky-500/10 px-2 py-0.5 text-xs text-sky-200 transition hover:border-sky-400"
                    >
                      {name}
                    </button>
                  ))
                )}
              </div>
            </div>

            <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-4">
              <p className="font-mono text-[11px] uppercase tracking-wider text-emerald-400">
                Payoffs ({lensEvaluation.payoffs.length})
              </p>
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                {lensEvaluation.payoffs.length === 0 ? (
                  <span className="text-xs text-slate-500">None classified by active lens.</span>
                ) : (
                  lensEvaluation.payoffs.map((name) => (
                    <button
                      key={name}
                      type="button"
                      onClick={() => onInspectCard?.(name)}
                      className="rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-xs text-emerald-200 transition hover:border-emerald-400"
                    >
                      {name}
                    </button>
                  ))
                )}
              </div>
            </div>

            <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-4">
              <p className="font-mono text-[11px] uppercase tracking-wider text-amber-400">
                Multipliers ({lensEvaluation.multipliers.length})
              </p>
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                {lensEvaluation.multipliers.length === 0 ? (
                  <span className="text-xs text-slate-500">None classified by active lens.</span>
                ) : (
                  lensEvaluation.multipliers.map((name) => (
                    <button
                      key={name}
                      type="button"
                      onClick={() => onInspectCard?.(name)}
                      className="rounded border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-xs text-amber-200 transition hover:border-amber-400"
                    >
                      {name}
                    </button>
                  ))
                )}
              </div>
            </div>
          </div>

          <div>
            <h4 className="mb-2.5 font-mono text-xs uppercase tracking-wider text-slate-400">
              Top Synergy Contributors
            </h4>
            <div className="grid gap-2 sm:grid-cols-2">
              {topSynergyCards.slice(0, 12).map((card) => (
                <button
                  key={card.name}
                  type="button"
                  onClick={() => onInspectCard?.(card.name)}
                  className="flex items-center justify-between gap-2 rounded-lg border border-slate-800 bg-[#0b1019] px-3.5 py-2.5 text-left text-xs transition hover:border-amber-500/45"
                >
                  <div className="min-w-0">
                    <p className="truncate font-medium text-slate-100">{card.name}</p>
                    <p className="truncate text-[11px] text-slate-400">
                      {card.lens_role} · CMC {card.raw_cmc.toFixed(0)} -&gt; eCMC{" "}
                      {card.effective_cmc.toFixed(1)}
                    </p>
                  </div>
                  <span className="shrink-0 rounded border border-emerald-500/35 bg-emerald-500/10 px-2 py-0.5 font-mono font-semibold text-emerald-300">
                    +{card.synergy_delta.toFixed(1)}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: IMPROVEMENT ADVISOR */}
      {activeTab === "improvements" && (
        <div className="mt-4 space-y-4">
          {officialBracket.downgrade_suggestions.length > 0 && (
            <div className="rounded-lg border border-amber-500/35 bg-amber-500/8 p-4 text-xs">
              <div className="flex items-center gap-2 font-semibold text-amber-300">
                <Lightbulb className="h-4 w-4" />
                Bracket Compliance Cuts (to lower Official Bracket)
              </div>
              <ul className="mt-2 space-y-1 text-slate-200">
                {officialBracket.downgrade_suggestions.map((tip, idx) => (
                  <li key={idx}>• {tip}</li>
                ))}
              </ul>
            </div>
          )}

          {improvements.length === 0 ? (
            <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-6 text-center text-xs text-slate-400">
              No urgent structural bottlenecks detected — curve, fixing, and interaction targets
              look well calibrated.
            </div>
          ) : (
            <div className="space-y-3">
              {improvements.map((item, idx) => {
                const priorityStyle =
                  item.priority === "high"
                    ? "border-rose-500/40 bg-rose-500/12 text-rose-300"
                    : item.priority === "medium"
                      ? "border-amber-500/40 bg-amber-500/12 text-amber-300"
                      : "border-slate-700 bg-slate-800 text-slate-300";

                return (
                  <article
                    key={`${item.category}-${idx}`}
                    className="rounded-lg border border-slate-800 bg-[#0b1019] p-4"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`rounded border px-2 py-0.5 font-mono text-[10px] font-semibold uppercase ${priorityStyle}`}
                      >
                        {item.priority}
                      </span>
                      <span className="rounded border border-slate-700 bg-slate-800/80 px-2 py-0.5 font-mono text-[10px] uppercase text-slate-300">
                        {item.category.replace("_", " ")}
                      </span>
                      <h4 className="text-sm font-semibold text-white">{item.title}</h4>
                    </div>
                    <p className="mt-2 text-xs leading-relaxed text-slate-300 sm:text-sm">
                      {item.description}
                    </p>
                    {item.target_cards.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-1.5">
                        {item.target_cards.map((name) => (
                          <button
                            key={name}
                            type="button"
                            onClick={() => onInspectCard?.(name)}
                            className="rounded border border-slate-700 bg-[#151d2b] px-2 py-0.5 text-xs text-slate-200 transition hover:border-amber-400"
                          >
                            {name}
                          </button>
                        ))}
                      </div>
                    )}
                  </article>
                );
              })}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
