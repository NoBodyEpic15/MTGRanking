import type { ComparisonSideInput, DeckComparisonReport } from "./deckCompare.ts";
import { deriveDefaultDeckName } from "./historyStorage.ts";
import { formatArchetypeLabel } from "./intelligence.ts";
import { formatEventCheckpointRange, formatSimRate, formatSimTurn } from "./simulation.ts";
import type { DeckAnalyzeResponse, EventTurnMetric } from "../types/api.ts";

export function buildSafeReportFilename(prefix: string, label: string): string {
  const slug =
    label
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "")
      .slice(0, 48) || "deck";
  const dateStamp = new Date().toISOString().slice(0, 10);
  return `${prefix}-${slug}-${dateStamp}.md`;
}

function formatIsoDate(generatedAt?: string): string {
  return (generatedAt ?? new Date().toISOString()).slice(0, 10);
}

function formatEventCheckpointsInline(checkpoints: EventTurnMetric[]): string {
  return checkpoints
    .map((cp) => `T${cp.turn}: ${formatSimRate(cp.rate)} [${formatEventCheckpointRange(cp)}]`)
    .join(" · ");
}

function formatSideProvenance(side: ComparisonSideInput): string {
  const engine = side.data.engine_version ?? side.engineVersion ?? "unknown";
  const formula = side.data.formula_version ?? side.formulaVersion;
  return `Engine v${engine}${formula ? ` · Formula ${formula}` : ""}`;
}

export function formatDeckAnalysisMarkdown(
  data: DeckAnalyzeResponse,
  options?: { engineVersion?: string | null; generatedAt?: string },
): string {
  const deckName = deriveDefaultDeckName(data);
  const commanders =
    data.commanders.map((c) => c.name ?? c.input_name).join(" & ") || "None specified";
  const colorIdentity =
    data.legality.color_identity.length > 0 ? data.legality.color_identity.join("") : "C";
  const engineVersion = data.engine_version ?? options?.engineVersion ?? null;
  const formulaVersion = data.formula_version ?? null;
  const { analysis, combos, simulation, intelligence } = data;

  const lines: string[] = [];
  lines.push(`# MTGRanking Report — ${deckName}`);
  lines.push("");
  lines.push(`- **Commanders:** ${commanders}`);
  lines.push(`- **Color Identity:** ${colorIdentity}`);
  lines.push(
    `- **Legality:** ${data.legality.total_cards} cards · ${
      data.legality.is_legal ? "Legal" : "Draft / Legality Warnings"
    }`,
  );
  lines.push(`- **Deck Hash:** \`#${data.deck_hash.slice(0, 12)}\``);
  lines.push(
    `- **Provenance:** ${engineVersion ? `Engine v${engineVersion}` : "Engine unknown"}${
      formulaVersion ? ` · Formula \`${formulaVersion}\`` : ""
    } · WotC Bracket Ruleset \`${analysis.official_bracket.ruleset_version}\``,
  );
  lines.push(`- **Generated:** ${formatIsoDate(options?.generatedAt)}`);
  lines.push("");

  lines.push("## Power, Build Quality & Official Bracket");
  lines.push("");
  lines.push(`- **Power Rating (Reference Score):** ${analysis.power_rating.toFixed(2)} / 10.0`);
  lines.push(`- **Deckbuilding Score:** ${analysis.deckbuilding_score.toFixed(1)}%`);
  lines.push(
    `- **Official WotC Bracket:** B${analysis.official_bracket.official_bracket} (${analysis.official_bracket.bracket_name})`,
  );
  lines.push(
    `- **Effective Play Bracket:** B${analysis.effective_bracket} (${analysis.effective_bracket_name})`,
  );
  lines.push(
    `- **Bracket Reality Check:** ${analysis.mismatch_alert.headline} — ${analysis.mismatch_alert.explanation}`,
  );
  lines.push(
    `- **Game Changers:** ${analysis.official_bracket.game_changer_count}${
      analysis.official_bracket.permanent_fast_mana_count > 0
        ? ` (${analysis.official_bracket.permanent_fast_mana_count} permanent fast mana)`
        : ""
    }${
      analysis.official_bracket.game_changers.length > 0
        ? ` — ${analysis.official_bracket.game_changers.map((g) => g.name).join(", ")}`
        : ""
    }`,
  );
  lines.push("");

  lines.push("## Active Commander Lenses & Curve");
  lines.push("");
  lines.push(
    `- **Mana Base & Curve:** ${analysis.total_lands} lands (${(
      analysis.untapped_land_ratio * 100
    ).toFixed(0)}% untapped) · Raw Avg ${analysis.raw_avg_cmc.toFixed(
      2,
    )} CMC -> Effective ${analysis.effective_avg_cmc.toFixed(2)} eCMC`,
  );
  if (analysis.active_lenses.length === 0) {
    lines.push("- **Active Lenses:** Default Standard Evaluation (no specialized Commander Lens)");
  } else {
    for (const lens of analysis.active_lenses) {
      lines.push(
        `- **${lens.display_name}** (confidence ${(lens.confidence * 100).toFixed(0)}%): ${
          lens.activation_reasons.join("; ") || "Rule match"
        }`,
      );
    }
  }
  lines.push("");

  lines.push("## 6-Pillar Breakdown");
  lines.push("");
  lines.push("| Pillar | Score | Weight | Summary |");
  lines.push("| --- | ---: | ---: | --- |");
  for (const pillar of analysis.pillars) {
    lines.push(
      `| ${pillar.label} | ${pillar.score.toFixed(2)} | ${(pillar.weight * 100).toFixed(0)}% | ${pillar.summary} |`,
    );
  }
  lines.push("");

  if (intelligence && intelligence.strategies.length > 0) {
    lines.push("## Detected Mechanical Strategies");
    lines.push("");
    for (const strat of intelligence.strategies.slice(0, 6)) {
      const roleTag = strat.commanders.length > 0 ? "Commander Theme" : "Secondary Candidate";
      const edges = strat.untruncated_edge_count ?? strat.edge_count;
      lines.push(
        `- **[${roleTag}] ${formatArchetypeLabel(strat.archetype)}:** ${strat.direct_support.length} direct support, ${strat.support.length} total support, ${edges} links`,
      );
    }
    if (intelligence.total_links > intelligence.links.length) {
      lines.push(
        `- _Preview truncated:_ UI received top ${intelligence.links.length} of ${intelligence.total_links} directed Oracle links.`,
      );
    }
    lines.push("");
  }

  lines.push("## Commander Spellbook Combos");
  lines.push("");
  if (data.combos_status === "unavailable" || Boolean(data.combo_warning)) {
    lines.push(
      `- **Lookup Unavailable (Coverage Unknown — do not interpret 0 as verified zero combos):** ${
        data.combo_warning ?? "Commander Spellbook service could not be reached."
      }`,
    );
  } else if (data.combos_status === "skipped") {
    lines.push("- **Lookup Skipped:** Decklist incomplete or below minimum combo check threshold.");
  } else {
    lines.push(
      `- **Summary (${data.combos_status === "cached" || combos.cached ? "Cached" : "Live"}):** ${combos.total_exact_combos} exact (${combos.two_card_combos.length} two-card, ${combos.three_card_combos.length} three-card, ${combos.four_plus_card_combos.length} four+-card) · ${combos.total_near_combos} near combos`,
    );
    const exactLines = [
      ...combos.two_card_combos,
      ...combos.three_card_combos,
      ...combos.four_plus_card_combos,
    ].slice(0, 8);
    for (const combo of exactLines) {
      const pieces = combo.pieces.map((p) => p.name).join(" + ");
      const result = combo.produces[0] ? ` -> ${combo.produces[0]}` : "";
      lines.push(`  - [${combo.piece_count}-card${combo.uses_commander ? ", Uses Commander" : ""}] ${pieces}${result}`);
    }
  }
  lines.push("");

  lines.push("## Goldfish Simulation Telemetry");
  lines.push("");
  if (!simulation) {
    lines.push(
      `- **Static Analysis Only (Simulation Unavailable):** ${
        data.simulation_warning ?? "Goldfish simulation requires a resolved 100-card Commander deck."
      }`,
    );
  } else {
    const payoffDisplay =
      simulation.lens_payoff_rate === null
        ? "Unavailable (no modeled payoff)"
        : simulation.lens_payoff_rate === 0
          ? "0.0% (0 hits)"
          : formatSimRate(simulation.lens_payoff_rate);
    lines.push(
      `- **Run Profile:** ${simulation.iterations.toLocaleString()} unopposed trials (${simulation.turns}T, seed ${
        simulation.seed ?? "Auto"
      })`,
    );
    lines.push(
      `- **Opening Hand & Flood/Screw:** Keepable ${formatSimRate(
        simulation.keepable_hand_rate,
      )} · Screw (<3 lands T5) ${formatSimRate(
        simulation.mana_screw_rate,
      )} · Flood (7+ lands T5) ${formatSimRate(simulation.mana_flood_rate)}`,
    );
    lines.push(
      `- **Mean Available Mana:** T2 ${simulation.avg_mana_t2.toFixed(2)} · T3 ${simulation.avg_mana_t3.toFixed(
        2,
      )} · T4 ${simulation.avg_mana_t4.toFixed(2)} · T5 ${simulation.avg_mana_t5.toFixed(2)}`,
    );
    lines.push(
      `- **Commander Reached:** ${formatSimRate(
        simulation.commander_cast_rate,
      )} (Avg ${formatSimTurn(simulation.avg_commander_cast_turn)})`,
    );
    lines.push(
      `- **Lens Payoff Reached:** ${payoffDisplay} (Avg ${formatSimTurn(
        simulation.avg_lens_payoff_turn,
      )})`,
    );
    if (simulation.commander_event?.checkpoints?.length) {
      lines.push(
        `- **Commander EventCurve Checkpoints (95% Wilson CI, sampling error only):** ${formatEventCheckpointsInline(
          simulation.commander_event.checkpoints,
        )}`,
      );
    }
    if (simulation.payoff_event?.checkpoints?.length) {
      lines.push(
        `- **Payoff EventCurve Checkpoints (95% Wilson CI, sampling error only):** ${formatEventCheckpointsInline(
          simulation.payoff_event.checkpoints,
        )}`,
      );
    }
    lines.push(
      "- _Disclaimer:_ Unopposed solitaire Goldfish telemetry evaluates mana consistency and trigger timing — never multiplayer win probability.",
    );
  }
  lines.push("");

  if (analysis.anti_synergies.length > 0) {
    lines.push("## Anti-Synergy Flags");
    lines.push("");
    for (const card of analysis.anti_synergies) {
      lines.push(`- **${card.name}** (${card.synergy_delta.toFixed(1)}): ${card.notes.join("; ") || "Lens anti-synergy"}`);
    }
    lines.push("");
  }

  if (analysis.improvements.length > 0) {
    lines.push("## Improvement Advisor");
    lines.push("");
    for (const imp of analysis.improvements.slice(0, 6)) {
      const targets = imp.target_cards.length > 0 ? ` [${imp.target_cards.join(", ")}]` : "";
      lines.push(`- **${imp.title}** (${imp.priority})${targets}: ${imp.description}`);
    }
    lines.push("");
  }

  return lines.join("\n").trim() + "\n";
}

export function formatDeckComparisonMarkdown(
  report: DeckComparisonReport,
  options?: { generatedAt?: string },
): string {
  const lines: string[] = [];
  lines.push(`# MTGRanking Comparison — ${report.sideA.label} vs ${report.sideB.label}`);
  lines.push("");
  lines.push(
    `- **Deck A (Baseline):** ${report.sideA.label} (\`#${report.sideA.data.deck_hash.slice(
      0,
      8,
    )}\`, ${formatSideProvenance(report.sideA)})`,
  );
  lines.push(
    `- **Deck B (Comparison):** ${report.sideB.label} (\`#${report.sideB.data.deck_hash.slice(
      0,
      8,
    )}\`, ${formatSideProvenance(report.sideB)})`,
  );
  lines.push(`- **Generated:** ${formatIsoDate(options?.generatedAt)}`);
  lines.push(
    "- **Evaluation Principle:** Trade-off evaluation only — MTGRanking never declares an automatic winner based solely on Power Rating.",
  );

  if (report.engineVersionMismatch) {
    lines.push(
      `- **Warning — Engine Version Mismatch:** A (v${
        report.sideA.engineVersion ?? "unknown"
      }) vs B (v${report.sideB.engineVersion ?? "unknown"})`,
    );
  }
  if (report.formulaVersionMismatch) {
    lines.push(
      `- **Warning — Formula Version Mismatch:** A (${
        report.sideA.formulaVersion ?? "unknown"
      }) vs B (${report.sideB.formulaVersion ?? "unknown"})`,
    );
  }
  lines.push("");

  lines.push("## Summary Metrics");
  lines.push("");
  lines.push("| Metric | Deck A | Deck B | Delta (B - A) |");
  lines.push("| --- | ---: | ---: | ---: |");
  lines.push(
    `| Power Rating (Ref) | ${report.powerA.toFixed(2)} | ${report.powerB.toFixed(2)} | ${
      report.powerDelta >= 0 ? "+" : ""
    }${report.powerDelta.toFixed(2)} |`,
  );
  lines.push(
    `| Deckbuilding Score | ${report.deckbuildingA.toFixed(1)}% | ${report.deckbuildingB.toFixed(
      1,
    )}% | ${report.deckbuildingDelta >= 0 ? "+" : ""}${report.deckbuildingDelta.toFixed(1)}% |`,
  );
  lines.push(
    `| Official WotC Bracket | B${report.officialBracketA} | B${report.officialBracketB} | ${
      report.officialBracketB - report.officialBracketA >= 0 ? "+" : ""
    }${report.officialBracketB - report.officialBracketA} |`,
  );
  lines.push(
    `| Effective Bracket | B${report.effectiveBracketA} | B${report.effectiveBracketB} | ${
      report.effectiveBracketB - report.effectiveBracketA >= 0 ? "+" : ""
    }${report.effectiveBracketB - report.effectiveBracketA} |`,
  );
  lines.push(
    `| Lands / Untapped | ${report.totalLandsA} (${(report.untappedRatioA * 100).toFixed(
      0,
    )}%) | ${report.totalLandsB} (${(report.untappedRatioB * 100).toFixed(0)}%) | ${
      report.totalLandsB - report.totalLandsA >= 0 ? "+" : ""
    }${report.totalLandsB - report.totalLandsA} lands |`,
  );
  lines.push(
    `| Effective Avg eCMC | ${report.effectiveAvgCmcA.toFixed(2)} | ${report.effectiveAvgCmcB.toFixed(
      2,
    )} | ${
      report.effectiveAvgCmcB - report.effectiveAvgCmcA >= 0 ? "+" : ""
    }${(report.effectiveAvgCmcB - report.effectiveAvgCmcA).toFixed(2)} |`,
  );
  lines.push(
    `| Exact Combos | ${report.combos.exactTotalA} | ${report.combos.exactTotalB} | ${
      report.combos.exactTotalB - report.combos.exactTotalA >= 0 ? "+" : ""
    }${report.combos.exactTotalB - report.combos.exactTotalA} |`,
  );
  lines.push("");

  lines.push("## Trade-Off Highlights");
  lines.push("");
  for (const item of report.tradeOffs) {
    lines.push(`- **${item.headline}:** ${item.detail}`);
  }
  lines.push("");

  lines.push("## 6-Pillar Deltas");
  lines.push("");
  lines.push("| Pillar | Deck A | Deck B | Delta (B - A) |");
  lines.push("| --- | ---: | ---: | ---: |");
  for (const p of report.pillars) {
    lines.push(
      `| ${p.label} | ${p.scoreA.toFixed(2)} | ${p.scoreB.toFixed(2)} | ${
        p.delta >= 0 ? "+" : ""
      }${p.delta.toFixed(2)} |`,
    );
  }
  lines.push("");

  lines.push("## Decklist Diff");
  lines.push("");
  lines.push(
    `- **Summary:** ${report.unchangedMainboardCopies} unchanged mainboard copies · ${report.cardsRemoved.length} removed entries · ${report.cardsAdded.length} added entries`,
  );
  if (report.commandersChanged) {
    if (report.commandersRemoved.length > 0) {
      lines.push(
        `- **Commanders Removed:** ${report.commandersRemoved.map((c) => c.name).join(", ")}`,
      );
    }
    if (report.commandersAdded.length > 0) {
      lines.push(
        `- **Commanders Added:** ${report.commandersAdded.map((c) => c.name).join(", ")}`,
      );
    }
  }
  if (report.cardsRemoved.length > 0) {
    lines.push(
      `- **Removed Cards:** ${report.cardsRemoved
        .map((c) => `-${c.deltaQuantity} ${c.name}`)
        .join(", ")}`,
    );
  }
  if (report.cardsAdded.length > 0) {
    lines.push(
      `- **Added Cards:** ${report.cardsAdded
        .map((c) => `+${c.deltaQuantity} ${c.name}`)
        .join(", ")}`,
    );
  }
  lines.push("");

  lines.push("## Spellbook Combos Diff");
  lines.push("");
  if (report.combos.unavailableA || report.combos.unavailableB) {
    lines.push(
      `- **Incomplete Lookup Notice:** ${
        report.combos.unavailableA
          ? `Deck A unavailable (${report.combos.warningA ?? "coverage unknown"}). `
          : ""
      }${
        report.combos.unavailableB
          ? `Deck B unavailable (${report.combos.warningB ?? "coverage unknown"}).`
          : ""
      }`,
    );
  }
  lines.push(
    `- **Changes:** Exact ${report.combos.exactTotalA} -> ${report.combos.exactTotalB} (+${report.combos.addedExact.length} gained / -${report.combos.removedExact.length} removed) · 2-card delta ${
      report.combos.twoCardDelta >= 0 ? "+" : ""
    }${report.combos.twoCardDelta}`,
  );
  lines.push("");

  lines.push("## Goldfish Simulation Comparison (Unopposed)");
  lines.push("");
  if (!report.simulation.hasA && !report.simulation.hasB) {
    lines.push("- **Static Analysis Only (Simulation Unavailable for both decks).**");
  } else {
    lines.push("| Simulation Metric | Deck A | Deck B | Delta (B - A) |");
    lines.push("| --- | ---: | ---: | ---: |");
    for (const row of report.simulation.metricRows) {
      const formatVal = (val: number | null, note?: string) => {
        if (note) return note;
        if (val === null || val === undefined || Number.isNaN(val)) return "Unknown";
        if (row.format === "count") return `${val.toLocaleString()} runs`;
        if (row.format === "rate") return formatSimRate(val, { zeroLabel: "0.0% (0 hits)" });
        if (row.format === "turn") return formatSimTurn(val);
        return val.toFixed(2);
      };
      const deltaStr =
        row.delta === null
          ? "—"
          : row.format === "rate"
            ? `${row.delta > 0 ? "+" : ""}${(row.delta * 100).toFixed(1)} pp`
            : row.format === "turn"
              ? `${row.delta > 0 ? "+" : ""}${row.delta.toFixed(2)}T`
              : `${row.delta > 0 ? "+" : ""}${row.delta.toFixed(2)}`;
      lines.push(
        `| ${row.label} | ${formatVal(row.valueA, row.noteA)} | ${formatVal(
          row.valueB,
          row.noteB,
        )} | ${deltaStr} |`,
      );
    }

    if (report.simulation.eventComparisons.length > 0) {
      lines.push("");
      lines.push("### Fixed-Horizon EventCurve Checkpoints (95% Wilson CIs)");
      lines.push("");
      lines.push("| Checkpoint | Deck A [95% CI] | Deck B [95% CI] | Status |");
      lines.push("| --- | ---: | ---: | --- |");
      for (const cp of report.simulation.eventComparisons) {
        const aCell = cp.metricA
          ? `${formatSimRate(cp.metricA.rate)} [${formatEventCheckpointRange(cp.metricA)}]`
          : "Unknown";
        const bCell = cp.metricB
          ? `${formatSimRate(cp.metricB.rate)} [${formatEventCheckpointRange(cp.metricB)}]`
          : "Unknown";
        const status =
          cp.intervalsOverlap === null
            ? "Single-sided"
            : cp.intervalsOverlap
              ? "CIs Overlap (Sampling Noise)"
              : "Separated CIs";
        lines.push(`| ${cp.eventLabel} by T${cp.turn} | ${aCell} | ${bCell} | ${status} |`);
      }
    } else if (report.simulation.hasA && report.simulation.hasB) {
      lines.push("");
      lines.push(
        "- _Monte Carlo Noise Note:_ No 95% Wilson confidence intervals are present on these payloads — treat small rate/turn deltas cautiously as potential sampling noise.",
      );
    }
  }

  return lines.join("\n").trim() + "\n";
}
