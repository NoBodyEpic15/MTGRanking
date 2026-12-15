import { HelpCircle, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import type { PillarKey } from "../types/api";

export interface MetricExplanation {
  title: string;
  measures: string;
  whyItMatters: string;
  howCalculated: string;
  contributingEvidence?: string;
  limitations: string;
}

export const METRIC_EXPLANATIONS: Record<
  | "power_rating"
  | "deckbuilding_score"
  | "official_bracket"
  | "effective_bracket"
  | "commander_intelligence"
  | "goldfish_simulation"
  | PillarKey,
  MetricExplanation
> = {
  power_rating: {
    title: "Absolute Power Rating (0.0 – 10.0)",
    measures:
      "Overall table strength across card quality, commander synergy, win conditions/combos, effective speed, interaction, and mana-base consistency.",
    whyItMatters:
      "Helps pod members match decks on real play velocity and lethality rather than relying solely on card bans or raw mana curve.",
    howCalculated:
      "Weighted sum of the six analytical pillar scores (clamped to 0.0–10.0), using Effective CMC (eCMC) from active Commander Lenses and Spellbook combo classifications.",
    limitations:
      "Currently uses the static analytical speed score while Goldfish simulation calibration is under validation. Does not model multiplayer politics or game win rates.",
  },
  deckbuilding_score: {
    title: "Deckbuilding Score (0% – 100%)",
    measures:
      "How cohesively the 99 utilizes its commander's strategy, mana requirements, interaction slots, and structural fundamentals.",
    whyItMatters:
      "Separates build quality from raw card ceiling: a focused casual commander can score high here without running cEDH staples.",
    howCalculated:
      "Weighted blend of Synergy (34%), Mana Base (26%), Interaction (20%), Card Quality (10%), and Wincons (10%) scaled to 100%, minus 4.5 points per anti-synergy copy.",
    limitations:
      "Reflects roles and lens rules recognized by the current engine; unconventional lines or unlisted synergies are not credited automatically.",
  },
  official_bracket: {
    title: "Official WotC Commander Bracket (Dec 2026)",
    measures:
      "The minimum deck bracket floor (1–5) dictated by the December 2026 Wizards of the Coast ruleset.",
    whyItMatters:
      "Identifies specific cards or 2-card combos that restrict which Commander pods a deck qualifies for under official rules.",
    howCalculated:
      "Deterministic checks over the 59 categorized Game Changers (Sol Ring exempt), permanent fast mana count, exact 2-card combos, mass land denial, and multi-extra-turn intent.",
    limitations:
      "If Commander Spellbook lookup failed or cards failed to resolve, combo-based bracket triggers may be incomplete.",
  },
  effective_bracket: {
    title: "Effective Play Bracket (1 – 5)",
    measures:
      "The practical table power tier implied by the deck's overall Power Rating.",
    whyItMatters:
      "Surfaces mismatches where a deck is legally Bracket 4 due to one Game Changer but plays like Bracket 2 (over-bracketed), or vice versa.",
    howCalculated:
      "Mapped from the deck's Power Rating thresholds and compared side-by-side against the Official WotC Bracket.",
    limitations:
      "Depends on current static analytical pillar calibration; does not account for pilot skill or pod-specific meta.",
  },
  commander_intelligence: {
    title: "Mechanical Card Intelligence & Strategy Themes",
    measures:
      "Front-face Oracle/type/keyword signal extraction (`provides` and `uses`), directed card-to-card links, and commander-anchored theme clusters.",
    whyItMatters:
      "Shows the exact Oracle text evidence explaining how cards feed each other mechanically and whether the 99 supports the commander's abilities.",
    howCalculated:
      "Matches cards that provide a mechanical channel with cards that use that channel, grouping linked pairs into strategy clusters with a >=3 direct-support threshold for commander themes.",
    limitations:
      "Experimental diagnostic signal kept strictly separate from Power Rating. Inspects front faces only, skips unresolved cards, truncates link previews above 120 edges, and lacks external Oracle tags when offline.",
  },
  goldfish_simulation: {
    title: "Unopposed Goldfish Role Simulation",
    measures:
      "Turn-by-turn available mana quartiles (P25 / Mean / P75), keepable opening 7 rate, screw/flood rates, and commander/payoff reach over the simulation horizon.",
    whyItMatters:
      "Reveals mana stumbles, mulligan consistency, and whether modeled commander/payoff curves actually materialize in early turns.",
    howCalculated:
      "1,000 deterministic seeded Monte Carlo draws with one free Commander mulligan heuristic, priority for untapped lands, ramp acceleration, and eCMC gating.",
    limitations:
      "Models unopposed goldfishing only — no opponents, stack interaction, combat, removal, or combo assembly in v1. Missing modeled payoffs report Unavailable rather than 0%.",
  },
  card_quality: {
    title: "Card Quality Pillar",
    measures:
      "Individual card efficiency and staple density using functional roles and EDHREC competitive signals rather than dollar price.",
    whyItMatters:
      "Measures baseline card strength per mana spent across the 99.",
    howCalculated:
      "Aggregates per-card quality ratings derived from canonical Oracle roles, mana efficiency, and Game Changer classification.",
    limitations:
      "Generic staples score higher individually even before deck-specific synergy adjustments.",
  },
  synergy: {
    title: "Synergy & Anti-Synergy Pillar",
    measures:
      "Density of Lens-classified Enablers, Payoffs, and Multipliers alongside explicit anti-synergy penalties.",
    whyItMatters:
      "Evaluates whether cards actively advance the commander's game plan instead of pulling against it.",
    howCalculated:
      "Scores positive Lens role density and synergy deltas while deducting penalties for anti-synergy inclusions (e.g., cheap dorks diluting Polymorph hits).",
    limitations:
      "Driven by Commander Lenses rather than full Card Intelligence V3 graph scores while calibration is in progress.",
  },
  wincons_combos: {
    title: "Wincons & Combos Pillar",
    measures:
      "Closing capability from Commander Spellbook exact lines, tutors, combat/drain finishers, and stax locks.",
    whyItMatters:
      "Distinguishes decks with compact game-ending lines from value engines without clear closers.",
    howCalculated:
      "Credits verified Spellbook combos deduplicated by core and weighted by outcome (direct win, damage, mana, card advantage), plus tutor and finisher counts.",
    limitations:
      "Does not verify whether situational prerequisites can be met in-game or whether a combo lookup outage occurred.",
  },
  effective_speed: {
    title: "Effective Speed & Velocity Pillar",
    measures:
      "How quickly the deck converts mana and commander discounts/cheats into board impact.",
    whyItMatters:
      "Captures real deployment speed for commanders that cheat or discount high-mana threats.",
    howCalculated:
      "Currently computed statically from Effective Average CMC (eCMC), ramp/fast-mana density, commander cost, and combo lethality.",
    limitations:
      "Simulation telemetry is displayed alongside for validation and does not overwrite this static pillar yet.",
  },
  interaction_resilience: {
    title: "Interaction & Resilience Pillar",
    measures:
      "Density of spot removal, counterspells/stack interaction, board wipes, and commander protection.",
    whyItMatters:
      "Indicates whether the deck can disrupt opponents and protect its own engine in a four-player pod.",
    howCalculated:
      "Counts mainboard cards tagged with removal, counterspell, sweeper, protection, and instant-speed disruption roles against Commander baselines.",
    limitations:
      "Counts role coverage rather than evaluating exact mana curves of modal spells.",
  },
  mana_base_consistency: {
    title: "Mana Base & Consistency Pillar",
    measures:
      "Land count, untapped land ratio, hypergeometric color pip hit probabilities, and sustainable card draw.",
    whyItMatters:
      "Measures how reliably you cast spells on curve without color screw or running out of cards.",
    howCalculated:
      "Computes exact hypergeometric probabilities for 1 color source by turn 3 and 2 sources by turn 4, paired with untapped land ratio and draw density.",
    limitations:
      "Uses fixed hypergeometric land/source counts without simulating fetchland sequencing chains in static mode.",
  },
};

interface MetricExplainerProps {
  explanation: MetricExplanation;
  evidenceItems?: string[];
  align?: "left" | "right";
}

export function MetricExplainer({
  explanation,
  evidenceItems,
  align = "right",
}: MetricExplainerProps) {
  const [open, setOpen] = useState(false);
  const wrapperRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;

    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setOpen(false);
      }
    }

    function handlePointerDown(e: MouseEvent) {
      if (wrapperRef.current && !wrapperRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    window.addEventListener("mousedown", handlePointerDown);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
      window.removeEventListener("mousedown", handlePointerDown);
    };
  }, [open]);

  return (
    <div
      ref={wrapperRef}
      className="relative inline-flex"
      onClick={(e) => e.stopPropagation()}
    >
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          setOpen((prev) => !prev);
        }}
        aria-expanded={open}
        aria-label={`Explain ${explanation.title}`}
        title={`What does ${explanation.title} measure?`}
        className="inline-flex h-5 w-5 items-center justify-center rounded-full border border-slate-700/80 bg-slate-800/70 text-slate-400 transition hover:border-amber-500/50 hover:text-amber-300"
      >
        <HelpCircle className="h-3.5 w-3.5" />
      </button>

      {open && (
        <div
          role="dialog"
          aria-label={`${explanation.title} explanation`}
          className={`absolute top-full z-40 mt-2 w-72 rounded-xl border border-slate-700 bg-[#0b1019] p-3.5 text-left text-xs text-slate-200 shadow-2xl sm:w-80 ${
            align === "left" ? "left-0" : "right-0"
          }`}
        >
          <div className="flex items-start justify-between gap-2 border-b border-slate-800 pb-2">
            <h4 className="font-semibold text-white">{explanation.title}</h4>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close explanation"
              className="rounded p-0.5 text-slate-400 hover:bg-slate-800 hover:text-white"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>

          <dl className="mt-2.5 space-y-2 text-[11px] leading-relaxed">
            <div>
              <dt className="font-mono text-[10px] uppercase tracking-wider text-sky-400">
                What it measures
              </dt>
              <dd className="text-slate-200">{explanation.measures}</dd>
            </div>
            <div>
              <dt className="font-mono text-[10px] uppercase tracking-wider text-emerald-400">
                Why it matters
              </dt>
              <dd className="text-slate-300">{explanation.whyItMatters}</dd>
            </div>
            <div>
              <dt className="font-mono text-[10px] uppercase tracking-wider text-amber-400">
                How it is calculated
              </dt>
              <dd className="text-slate-300">{explanation.howCalculated}</dd>
            </div>
            {(evidenceItems && evidenceItems.length > 0) || explanation.contributingEvidence ? (
              <div>
                <dt className="font-mono text-[10px] uppercase tracking-wider text-slate-400">
                  Contributing evidence
                </dt>
                {evidenceItems && evidenceItems.length > 0 ? (
                  <dd className="mt-0.5 flex flex-wrap gap-1">
                    {evidenceItems.slice(0, 6).map((item, idx) => (
                      <span
                        key={`${item}-${idx}`}
                        className="rounded border border-slate-700 bg-[#0f1520] px-1.5 py-0.5 text-[10px] text-slate-200"
                      >
                        {item}
                      </span>
                    ))}
                  </dd>
                ) : (
                  <dd className="text-slate-300">{explanation.contributingEvidence}</dd>
                )}
              </div>
            ) : null}
            <div>
              <dt className="font-mono text-[10px] uppercase tracking-wider text-rose-400">
                Limitations
              </dt>
              <dd className="text-slate-400">{explanation.limitations}</dd>
            </div>
          </dl>
        </div>
      )}
    </div>
  );
}
