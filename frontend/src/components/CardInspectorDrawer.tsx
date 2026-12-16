import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Crown,
  FlaskConical,
  RefreshCw,
  ShieldAlert,
  Swords,
  Tag,
  X,
} from "lucide-react";
import { useEffect, useState } from "react";

import { buildCardInspectorData, describeSacrificeActor } from "../lib/cardInspector";
import { MANA_COLOR_META, getCardImageUrl, hasDoubleFacedImages } from "../lib/cards";
import { formatArchetypeLabel, formatChannelLabel } from "../lib/intelligence";
import type { DeckAnalyzeResponse } from "../types/api";

interface CardInspectorDrawerProps {
  open: boolean;
  data: DeckAnalyzeResponse;
  cardName: string | null;
  onSelectCard: (cardName: string) => void;
  onOpenSynergyExplorer?: (cardName: string) => void;
  onClose: () => void;
}

export function CardInspectorDrawer({
  open,
  data,
  cardName,
  onSelectCard,
  onOpenSynergyExplorer,
  onClose,
}: CardInspectorDrawerProps) {
  const [faceIndex, setFaceIndex] = useState(0);

  useEffect(() => {
    setFaceIndex(0);
  }, [cardName]);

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

  if (!open || !cardName) return null;

  const info = buildCardInspectorData(data, cardName);
  const { card, breakdown, lensAdjustment, intelligenceSummary } = info;
  const isDfc = card ? hasDoubleFacedImages(card) : false;
  const imageUrl = card ? getCardImageUrl(card, faceIndex, "normal") : null;

  const combinedTags = Array.from(
    new Set([...(card?.oracle_tags ?? []), ...(breakdown?.roles ?? [])]),
  );

  const antiSynergyReason =
    breakdown?.anti_synergy_reason ?? lensAdjustment?.anti_synergy_reason ?? null;

  const unparsedSacrifices = info.v3Attributes?.unparsedSacrifices ?? [];

  const hasLimitationsOrWarnings = Boolean(
    antiSynergyReason ||
      info.bracketTriggers.length > 0 ||
      info.relatedImprovements.length > 0 ||
      unparsedSacrifices.length > 0 ||
      intelligenceSummary.isSkipped ||
      (card && !card.resolved),
  );

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-xs"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label={`Card Inspector: ${info.displayName}`}
        onClick={(e) => e.stopPropagation()}
        className="flex h-full w-full max-w-2xl flex-col border-l border-slate-800 bg-[#0b1019] text-slate-100 shadow-2xl"
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-3 border-b border-slate-800 px-5 py-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-amber-400">
                Card Inspector
              </span>
              {card && (
                <span className="rounded border border-slate-700 bg-slate-800/80 px-1.5 py-0.5 font-mono text-[10px] uppercase text-slate-300">
                  {card.quantity}x {card.section}
                </span>
              )}
              {card && !card.resolved && (
                <span className="rounded border border-rose-500/40 bg-rose-500/12 px-1.5 py-0.5 font-mono text-[10px] text-rose-300">
                  Unresolved
                </span>
              )}
            </div>
            <h3 className="mt-1 truncate text-lg font-semibold text-white">
              {info.displayName}
            </h3>
            {card && (
              <p className="mt-0.5 text-xs text-slate-400">
                {card.mana_cost ? `${card.mana_cost} · ` : ""}
                {card.type_line || "Type unavailable"}
              </p>
            )}
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close card inspector"
            className="rounded-lg border border-slate-800 p-1.5 text-slate-400 transition hover:border-slate-700 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Scrollable Content */}
        <div className="flex-1 space-y-5 overflow-y-auto p-5 text-xs">
          {/* Card Image + Oracle Text */}
          <div className="grid gap-4 rounded-xl border border-slate-800 bg-[#0f1520] p-4 sm:grid-cols-[180px_1fr]">
            <div>
              {imageUrl ? (
                <div className="relative overflow-hidden rounded-lg border border-slate-700 bg-slate-900">
                  <img
                    src={imageUrl}
                    alt={info.displayName}
                    className="aspect-[5/7] w-full object-cover"
                  />
                  {isDfc && (
                    <button
                      type="button"
                      onClick={() => setFaceIndex((f) => (f === 0 ? 1 : 0))}
                      className="mt-0 inline-flex w-full items-center justify-center gap-1.5 border-t border-slate-700 bg-[#080c12] py-1.5 text-[11px] font-medium text-slate-200 hover:text-amber-300"
                    >
                      <RefreshCw className="h-3 w-3" />
                      Show {faceIndex === 0 ? "Back Face" : "Front Face"}
                    </button>
                  )}
                </div>
              ) : (
                <div className="flex aspect-[5/7] w-full items-center justify-center rounded-lg border border-dashed border-slate-700 bg-[#0b1019] p-3 text-center text-[11px] text-slate-500">
                  {card
                    ? "No Scryfall card image available."
                    : "Card is not in the imported decklist."}
                </div>
              )}
            </div>

            <div className="space-y-3">
              {card ? (
                <>
                  {card.card_faces.length >= 2 ? (
                    <div className="space-y-2.5">
                      {card.card_faces.map((face, idx) => (
                        <div
                          key={`${face.name}-${idx}`}
                          className="rounded-lg border border-slate-800 bg-[#0b1019] p-3"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-1 text-[11px]">
                            <span className="font-semibold text-white">{face.name}</span>
                            <span className="font-mono text-slate-400">{face.mana_cost ?? ""}</span>
                          </div>
                          <p className="mt-0.5 text-[11px] text-slate-400">{face.type_line}</p>
                          <p className="mt-1.5 whitespace-pre-line leading-relaxed text-slate-200">
                            {face.oracle_text || "No Oracle rules text."}
                          </p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3">
                      <p className="font-mono text-[10px] uppercase tracking-wider text-slate-400">
                        Oracle Text
                      </p>
                      <p className="mt-1.5 whitespace-pre-line leading-relaxed text-slate-200">
                        {card.oracle_text || "No Oracle rules text."}
                      </p>
                    </div>
                  )}

                  <div className="flex flex-wrap gap-2 font-mono text-[11px]">
                    <span className="rounded border border-slate-700 bg-[#0b1019] px-2 py-1 text-slate-200">
                      CMC: {card.cmc.toFixed(0)}
                    </span>
                    {breakdown && (
                      <span
                        className={`rounded border px-2 py-1 ${
                          breakdown.effective_cmc < breakdown.raw_cmc
                            ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                            : "border-slate-700 bg-[#0b1019] text-slate-300"
                        }`}
                      >
                        Effective eCMC: {breakdown.effective_cmc.toFixed(1)}
                      </span>
                    )}
                    {card.edhrec_rank !== null && (
                      <span className="rounded border border-slate-700 bg-[#0b1019] px-2 py-1 text-slate-300">
                        EDHREC #{card.edhrec_rank.toLocaleString()}
                      </span>
                    )}
                  </div>
                </>
              ) : (
                <div className="rounded-lg border border-slate-800 bg-[#0b1019] p-3 text-slate-300">
                  <strong>{info.displayName}</strong> is referenced in a combo or missing-card slot
                  and is not currently part of the resolved 100-card decklist.
                </div>
              )}
            </div>
          </div>

          {/* Detected Roles, Scores & Tags */}
          {(breakdown || combinedTags.length > 0 || info.gameChanger) && (
            <div className="rounded-xl border border-slate-800 bg-[#0f1520] p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h4 className="flex items-center gap-1.5 font-mono text-[11px] uppercase tracking-wider text-slate-300">
                  <Tag className="h-3.5 w-3.5 text-amber-400" />
                  Detected Roles &amp; Evaluation Context
                </h4>
                {breakdown && (
                  <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
                    <span className="rounded border border-sky-500/35 bg-sky-500/10 px-2 py-0.5 text-sky-300">
                      Quality {breakdown.quality_score.toFixed(1)}
                    </span>
                    <span
                      className={`rounded border px-2 py-0.5 ${
                        breakdown.synergy_delta > 0
                          ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                          : breakdown.synergy_delta < 0
                            ? "border-rose-500/35 bg-rose-500/10 text-rose-300"
                            : "border-slate-700 bg-slate-800 text-slate-300"
                      }`}
                    >
                      Lens Delta{" "}
                      {breakdown.synergy_delta > 0
                        ? `+${breakdown.synergy_delta.toFixed(1)}`
                        : breakdown.synergy_delta.toFixed(1)}
                    </span>
                  </div>
                )}
              </div>

              <div className="mt-3 flex flex-wrap gap-1.5">
                {breakdown && (
                  <span
                    className={`rounded border px-2 py-0.5 font-mono text-[11px] uppercase ${
                      breakdown.lens_role === "anti_synergy"
                        ? "border-rose-500/40 bg-rose-500/12 text-rose-300"
                        : breakdown.lens_role === "neutral"
                          ? "border-slate-700 bg-slate-800 text-slate-300"
                          : "border-emerald-500/40 bg-emerald-500/12 text-emerald-300"
                    }`}
                  >
                    Lens Role: {breakdown.lens_role}
                  </span>
                )}
                {info.gameChanger && (
                  <span className="rounded border border-amber-500/45 bg-amber-500/15 px-2 py-0.5 font-mono text-[11px] text-amber-300">
                    Game Changer ({info.gameChanger.category.replace("_", " ")})
                    {info.gameChanger.is_permanent_fast_mana ? " · Permanent Fast Mana" : ""}
                  </span>
                )}
                {combinedTags.map((tag) => (
                  <span
                    key={tag}
                    className="rounded border border-slate-700 bg-[#0b1019] px-2 py-0.5 font-mono text-[10px] text-slate-300"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Anti-Synergies, Bracket Triggers & Limitations */}
          {hasLimitationsOrWarnings && (
            <div className="rounded-xl border border-rose-500/35 bg-rose-500/8 p-4">
              <h4 className="flex items-center gap-1.5 font-mono text-[11px] uppercase tracking-wider text-rose-300">
                <ShieldAlert className="h-3.5 w-3.5" />
                Conflicts, Bracket Triggers &amp; Limitations
              </h4>
              <ul className="mt-2.5 space-y-2">
                {antiSynergyReason && (
                  <li className="rounded border border-rose-500/30 bg-[#0b1019] px-3 py-2 text-rose-200">
                    <strong>Anti-Synergy:</strong> {antiSynergyReason}
                  </li>
                )}
                {info.bracketTriggers.map((trigger, idx) => (
                  <li
                    key={`${trigger.rule}-${idx}`}
                    className="rounded border border-amber-500/30 bg-[#0b1019] px-3 py-2 text-amber-200"
                  >
                    <strong>Official Bracket {trigger.minimum_bracket}+ Trigger:</strong>{" "}
                    {trigger.message}
                  </li>
                ))}
                {info.relatedImprovements.map((imp, idx) => (
                  <li
                    key={`${imp.category}-${idx}`}
                    className="rounded border border-amber-500/30 bg-[#0b1019] px-3 py-2 text-slate-200"
                  >
                    <strong className="text-amber-300">{imp.title}:</strong> {imp.description}
                  </li>
                ))}
                {unparsedSacrifices.map((clause, idx) => (
                  <li
                    key={`unparsed-sac-${idx}`}
                    className="rounded border border-sky-500/30 bg-[#0b1019] px-3 py-2 text-sky-100"
                  >
                    <strong>Parser Abstention (Unparsed Sacrifice Clause):</strong>{" "}
                    <span className="font-mono text-[11px] text-sky-200">{clause}</span>
                    <p className="mt-1 text-[11px] text-slate-400">
                      The mechanical parser intentionally abstained rather than guessing actor or
                      payment structure for this clause.
                    </p>
                  </li>
                ))}
                {(intelligenceSummary.isSkipped || (card && !card.resolved)) && (
                  <li className="rounded border border-amber-500/30 bg-[#0b1019] px-3 py-2 text-amber-200">
                    This card was unresolved in the active catalog and skipped during mechanical
                    signal extraction.
                  </li>
                )}
              </ul>
            </div>
          )}

          {/* Mechanical Signals & Oracle Evidence */}
          <div className="rounded-xl border border-slate-800 bg-[#0f1520] p-4">
            <h4 className="flex items-center gap-1.5 font-mono text-[11px] uppercase tracking-wider text-sky-400">
              <FlaskConical className="h-3.5 w-3.5" />
              Mechanical Signals &amp; Oracle Evidence
            </h4>

            {!intelligenceSummary.hasIntelligencePayload ? (
              <p className="mt-2 text-slate-400">
                Card Intelligence signal data is not present on this response.
              </p>
            ) : intelligenceSummary.providesSignals.length === 0 &&
              intelligenceSummary.usesSignals.length === 0 ? (
              <div className="mt-2.5 rounded-lg border border-slate-800 bg-[#0b1019] p-3 text-slate-400">
                No mechanical channel signals matched under current Oracle pattern rules. Missing
                recognition reflects pattern coverage only — not that this card is weak or
                off-plan.
              </div>
            ) : (
              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                <div>
                  <p className="mb-1.5 font-mono text-[10px] uppercase tracking-wider text-sky-300">
                    Provides / Enables ({intelligenceSummary.providesSignals.length})
                  </p>
                  {intelligenceSummary.providesSignals.length === 0 ? (
                    <p className="text-slate-500">None detected.</p>
                  ) : (
                    <div className="space-y-1.5">
                      {intelligenceSummary.providesSignals.map((sig, i) => (
                        <div
                          key={`${sig.channel}-${i}`}
                          className="rounded border border-slate-800 bg-[#0b1019] p-2.5"
                        >
                          <div className="flex items-center justify-between gap-2 font-mono text-[10px]">
                            <span className="text-sky-300">
                              {formatChannelLabel(sig.channel)}
                            </span>
                            <span className="text-slate-500">{sig.origin}</span>
                          </div>
                          <p className="mt-1 text-[11px] text-slate-300">{sig.evidence}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div>
                  <p className="mb-1.5 font-mono text-[10px] uppercase tracking-wider text-emerald-300">
                    Uses / Requires ({intelligenceSummary.usesSignals.length})
                  </p>
                  {intelligenceSummary.usesSignals.length === 0 ? (
                    <p className="text-slate-500">None detected.</p>
                  ) : (
                    <div className="space-y-1.5">
                      {intelligenceSummary.usesSignals.map((sig, i) => (
                        <div
                          key={`${sig.channel}-${i}`}
                          className="rounded border border-slate-800 bg-[#0b1019] p-2.5"
                        >
                          <div className="flex items-center justify-between gap-2 font-mono text-[10px]">
                            <span className="text-emerald-300">
                              {formatChannelLabel(sig.channel)}
                            </span>
                            <span className="text-slate-500">{sig.origin}</span>
                          </div>
                          <p className="mt-1 text-[11px] text-slate-300">{sig.evidence}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Supported Strategies */}
          {intelligenceSummary.strategiesSupported.length > 0 && (
            <div className="rounded-xl border border-slate-800 bg-[#0f1520] p-4">
              <h4 className="mb-2.5 font-mono text-[11px] uppercase tracking-wider text-slate-300">
                Supported Strategies ({intelligenceSummary.strategiesSupported.length})
              </h4>
              <div className="space-y-2">
                {intelligenceSummary.strategiesSupported.map((item) => (
                  <div
                    key={item.strategy.archetype}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800 bg-[#0b1019] px-3 py-2"
                  >
                    <span className="font-semibold text-white">
                      {formatArchetypeLabel(item.strategy.archetype)}
                    </span>
                    <div className="flex flex-wrap gap-1 font-mono text-[10px]">
                      {item.isAnchoredCommander && (
                        <span className="rounded border border-amber-500/40 bg-amber-500/12 px-1.5 py-0.5 text-amber-300">
                          Anchored Commander
                        </span>
                      )}
                      {item.isDirectSupport && (
                        <span className="rounded border border-sky-500/40 bg-sky-500/12 px-1.5 py-0.5 text-sky-300">
                          Direct Support
                        </span>
                      )}
                      {!item.isDirectSupport && item.isSupport && (
                        <span className="rounded border border-slate-700 bg-slate-800 px-1.5 py-0.5 text-slate-300">
                          Support
                        </span>
                      )}
                      {item.isRecipient && (
                        <span className="rounded border border-emerald-500/40 bg-emerald-500/12 px-1.5 py-0.5 text-emerald-300">
                          Recipient / Payoff
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Mechanically Connected Cards */}
          {intelligenceSummary.hasIntelligencePayload && (
            <div className="rounded-xl border border-slate-800 bg-[#0f1520] p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h4 className="font-mono text-[11px] uppercase tracking-wider text-slate-300">
                  Mechanically Connected Cards (Preview)
                </h4>
                <div className="flex flex-wrap items-center gap-2">
                  {intelligenceSummary.linksTruncated && (
                    <span className="inline-flex items-center gap-1 font-mono text-[10px] text-amber-300">
                      <AlertTriangle className="h-3 w-3" />
                      Capped at {intelligenceSummary.shownDeckLinks}/
                      {intelligenceSummary.totalDeckLinks} deck links
                    </span>
                  )}
                  {onOpenSynergyExplorer && (
                    <button
                      type="button"
                      onClick={() => onOpenSynergyExplorer(info.displayName)}
                      className="rounded border border-sky-500/40 bg-sky-500/10 px-2 py-0.5 text-[11px] font-medium text-sky-300 hover:bg-sky-500/20"
                    >
                      Explore in Synergy Graph
                    </button>
                  )}
                </div>
              </div>

              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                <div>
                  <p className="mb-1.5 font-mono text-[10px] uppercase tracking-wider text-sky-400">
                    Supports / Enables ({intelligenceSummary.outgoingLinks.length})
                  </p>
                  {intelligenceSummary.outgoingLinks.length === 0 ? (
                    <p className="text-slate-500">No outgoing preview links.</p>
                  ) : (
                    <div className="flex flex-wrap gap-1.5">
                      {intelligenceSummary.outgoingLinks.map((link, idx) => (
                        <button
                          key={`${link.target}-${link.channel}-${idx}`}
                          type="button"
                          onClick={() => onSelectCard(link.target)}
                          className="inline-flex items-center gap-1 rounded border border-sky-500/30 bg-[#0b1019] px-2 py-1 text-[11px] text-sky-200 transition hover:border-sky-400"
                        >
                          <ArrowRight className="h-3 w-3 shrink-0 text-sky-400" />
                          <span>{link.target}</span>
                          <span className="font-mono text-[10px] text-slate-400">
                            · {formatChannelLabel(link.channel)}
                          </span>
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                <div>
                  <p className="mb-1.5 font-mono text-[10px] uppercase tracking-wider text-emerald-400">
                    Enabled By ({intelligenceSummary.incomingLinks.length})
                  </p>
                  {intelligenceSummary.incomingLinks.length === 0 ? (
                    <p className="text-slate-500">No incoming preview links.</p>
                  ) : (
                    <div className="flex flex-wrap gap-1.5">
                      {intelligenceSummary.incomingLinks.map((link, idx) => (
                        <button
                          key={`${link.source}-${link.channel}-${idx}`}
                          type="button"
                          onClick={() => onSelectCard(link.source)}
                          className="inline-flex items-center gap-1 rounded border border-emerald-500/30 bg-[#0b1019] px-2 py-1 text-[11px] text-emerald-200 transition hover:border-emerald-400"
                        >
                          <ArrowLeft className="h-3 w-3 shrink-0 text-emerald-400" />
                          <span>{link.source}</span>
                          <span className="font-mono text-[10px] text-slate-400">
                            · {formatChannelLabel(link.channel)}
                          </span>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* Combos Involving This Card */}
          <div className="rounded-xl border border-slate-800 bg-[#0f1520] p-4">
            <h4 className="flex items-center gap-1.5 font-mono text-[11px] uppercase tracking-wider text-slate-300">
              <Swords className="h-3.5 w-3.5 text-amber-400" />
              Relevant Combos ({info.combos.length})
            </h4>

            {data.combo_warning && (
              <p className="mt-2 text-amber-300">
                Commander Spellbook lookup unavailable — combo data may be missing.
              </p>
            )}

            {info.combos.length === 0 ? (
              <p className="mt-2 text-slate-400">
                No confirmed or near Spellbook combos matched involving this card.
              </p>
            ) : (
              <div className="mt-3 space-y-2.5">
                {info.combos.map(({ bucket, entry }) => (
                  <div
                    key={`${bucket}-${entry.id}`}
                    className="rounded-lg border border-slate-800 bg-[#0b1019] p-3"
                  >
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span
                        className={`rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold ${
                          bucket === "near"
                            ? "border-slate-700 bg-slate-800 text-slate-300"
                            : bucket === "2"
                              ? "border-rose-500/40 bg-rose-500/12 text-rose-300"
                              : "border-sky-500/40 bg-sky-500/12 text-sky-300"
                        }`}
                      >
                        {bucket === "near" ? "NEAR COMBO" : `${entry.piece_count}-CARD`}
                      </span>
                      {entry.uses_commander && (
                        <span className="inline-flex items-center gap-1 rounded border border-amber-500/40 bg-amber-500/12 px-1.5 py-0.5 font-mono text-[10px] text-amber-300">
                          <Crown className="h-3 w-3" />
                          Uses Commander
                        </span>
                      )}
                      {entry.mana_needed && (
                        <span className="font-mono text-[10px] text-slate-400">
                          {entry.mana_needed}
                        </span>
                      )}
                    </div>

                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {entry.pieces.map((piece) => (
                        <button
                          key={piece.name}
                          type="button"
                          onClick={() => onSelectCard(piece.name)}
                          className={`rounded border px-2 py-0.5 text-[11px] transition hover:border-amber-400 ${
                            piece.is_in_deck
                              ? "border-slate-700 bg-[#0f1520] text-slate-200"
                              : "border-amber-500/40 border-dashed bg-amber-500/5 text-amber-200"
                          }`}
                        >
                          {piece.name}
                          {!piece.is_in_deck ? " (Missing)" : ""}
                        </button>
                      ))}
                    </div>

                    {entry.produces.length > 0 && (
                      <p className="mt-2 text-[11px] text-emerald-300">
                        Produces: {entry.produces.join(", ")}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Structured R4 Card Intelligence V3+ Attributes */}
          {info.v3Attributes && (
            <div className="rounded-xl border border-slate-800 bg-[#0f1520] p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h4 className="font-mono text-[11px] uppercase tracking-wider text-sky-300">
                  Card Intelligence V3+ Attributes
                </h4>
                <div className="flex flex-wrap gap-1.5 font-mono text-[10px]">
                  {info.v3Attributes.activationSpeed && (
                    <span className="rounded border border-sky-500/35 bg-sky-500/10 px-2 py-0.5 text-sky-200">
                      Timing: {info.v3Attributes.activationSpeed.replace(/_/g, " ")}
                    </span>
                  )}
                  {info.v3Attributes.summoningSickRelevant !== null && (
                    <span className="rounded border border-amber-500/35 bg-amber-500/10 px-2 py-0.5 text-amber-200">
                      Summoning Sickness:{" "}
                      {info.v3Attributes.summoningSickRelevant ? "Relevant" : "Unaffected"}
                    </span>
                  )}
                </div>
              </div>

              {info.v3Attributes.colorsProduced.length > 0 && (
                <div>
                  <p className="mb-1 font-mono text-[10px] uppercase tracking-wider text-slate-400">
                    Mana Colors Produced
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {info.v3Attributes.colorsProduced.map((color) => {
                      const meta = MANA_COLOR_META[color] ?? MANA_COLOR_META.C;
                      return (
                        <span
                          key={color}
                          className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${meta.badgeClass}`}
                        >
                          {color} · {meta.name}
                        </span>
                      );
                    })}
                  </div>
                </div>
              )}

              {info.v3Attributes.conditions.length > 0 && (
                <div>
                  <p className="mb-1 font-mono text-[10px] uppercase tracking-wider text-slate-400">
                    Detected Conditions
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {info.v3Attributes.conditions.map((cond) => (
                      <span
                        key={cond}
                        className="rounded border border-slate-700 bg-[#0b1019] px-2 py-0.5 text-[11px] text-slate-200"
                      >
                        {cond}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {info.v3Attributes.sacrificeChoices.length > 0 && (
                <div>
                  <p className="mb-1 font-mono text-[10px] uppercase tracking-wider text-slate-400">
                    Parsed Sacrifice Costs &amp; Choices ({info.v3Attributes.sacrificeChoices.length})
                  </p>
                  <div className="space-y-1.5">
                    {info.v3Attributes.sacrificeChoices.map((sac, idx) => {
                      const actorDesc = describeSacrificeActor(sac.actor);
                      return (
                        <div
                          key={`sac-${idx}-${sac.actor}-${sac.timing}`}
                          className="rounded border border-slate-800 bg-[#0b1019] p-2.5"
                        >
                          <div className="flex flex-wrap items-center gap-1.5 font-mono text-[10px]">
                            <span
                              className={`rounded border px-1.5 py-0.5 ${actorDesc.badgeClass}`}
                            >
                              {actorDesc.label}
                            </span>
                            <span className="rounded border border-slate-700 bg-slate-900 px-1.5 py-0.5 text-slate-300">
                              timing: {sac.timing}
                            </span>
                            <span className="rounded border border-sky-500/35 bg-sky-500/10 px-1.5 py-0.5 text-sky-300">
                              kinds: {sac.kinds.map((kind) =>
                                sac.other_only_kinds?.includes(kind) ? `another ${kind}` : kind,
                              ).join(" / ")}
                            </span>
                            {sac.optional && (
                              <span className="rounded border border-slate-700 bg-slate-900 px-1.5 py-0.5 text-slate-300">
                                optional
                              </span>
                            )}
                            {sac.another && (
                              <span className="rounded border border-slate-700 bg-slate-900 px-1.5 py-0.5 text-slate-300">
                                another permanent
                              </span>
                            )}
                          </div>
                          <p className="mt-1.5 text-[11px] text-slate-400">
                            {actorDesc.explanation}
                          </p>
                          <p className="mt-1 text-[11px] text-slate-300">{sac.evidence}</p>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {info.v3Attributes.unparsedSacrifices.length > 0 && (
                <div>
                  <p className="mb-1 font-mono text-[10px] uppercase tracking-wider text-sky-300">
                    Parser Abstentions: Unparsed Sacrifice Clauses (
                    {info.v3Attributes.unparsedSacrifices.length})
                  </p>
                  <div className="space-y-1.5">
                    {info.v3Attributes.unparsedSacrifices.map((clause, idx) => (
                      <div
                        key={`v3-unparsed-sac-${idx}`}
                        className="rounded border border-sky-500/30 bg-[#0b1019] p-2.5 text-[11px] text-sky-100"
                      >
                        <p className="font-mono text-sky-200">{clause}</p>
                        <p className="mt-1 text-slate-400">
                          Left unparsed intentionally — mixed/non-standard sacrifice phrasing is not
                          assumed to match simple permanent-sacrifice patterns.
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {info.v3Attributes.backFaceSignals.length > 0 && (
                <div>
                  <p className="mb-1 font-mono text-[10px] uppercase tracking-wider text-slate-400">
                    Alternate-Face Mechanical Signals ({info.v3Attributes.backFaceSignals.length})
                  </p>
                  <p className="mb-1.5 text-[11px] text-slate-400">
                    Strategy links use the front-face profile. Playing or reaching an alternate
                    face can have additional requirements.
                  </p>
                  <div className="space-y-1.5">
                    {info.v3Attributes.backFaceSignals.map((sig, idx) => (
                      <div
                        key={`${sig.channel}-${sig.direction}-${idx}`}
                        className="rounded border border-slate-800 bg-[#0b1019] p-2.5"
                      >
                        <div className="flex items-center justify-between gap-2 font-mono text-[10px]">
                          <span className="text-sky-300">
                            {sig.direction === "provides" ? "Provides" : "Uses"} ·{" "}
                            {formatChannelLabel(sig.channel)}
                          </span>
                          <span className="text-slate-500">{sig.origin}</span>
                        </div>
                        <p className="mt-1 text-[11px] text-slate-300">{sig.evidence}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {!info.v3Attributes && intelligenceSummary.profile && (
            <div className="rounded-xl border border-slate-800 bg-[#0f1520] p-4">
              <h4 className="font-mono text-[11px] uppercase tracking-wider text-slate-400">
                Card Intelligence V3+ Attributes
              </h4>
              <p className="mt-1.5 text-[11px] text-slate-400">
                No extended V3 mana colors, activation timing, summoning-sickness flags,
                conditions, sacrifice structures, or back-face signals were detected from printed
                Oracle rules. Missing attributes reflect parser scope only, not a weakness verdict.
              </p>
            </div>
          )}

          {/* Forward-compatible slot for future Card Intelligence V3+ extensions */}
          {info.futureV3Metadata && Object.keys(info.futureV3Metadata).length > 0 && (
            <div className="rounded-xl border border-slate-800 bg-[#0f1520] p-4">
              <h4 className="font-mono text-[11px] uppercase tracking-wider text-slate-400">
                Extended Card Intelligence Metadata
              </h4>
              <pre className="mt-2 overflow-x-auto font-mono text-[11px] text-slate-300">
                {JSON.stringify(info.futureV3Metadata, null, 2)}
              </pre>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
