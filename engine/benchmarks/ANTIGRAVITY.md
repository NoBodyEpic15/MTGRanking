# Antigravity handoff • API and dashboard

Pull the latest main of NoBodyEpic15/MTGRanking. Read AGENTS.md and PROGRESS.md
first. Inspect merged PR #4 and any later integration work. Use a fresh branch
feat/goldfish-api-dashboard. Review the Codex research branch before changing
shared contracts. Leave simulator, benchmarks and scoring logic to Codex.

1. In POST /api/v1/analyze, reuse resolved entries and existing lens results.
   Run from_resolved and GoldfishSimulator with 1,000 seeded trials for complete,
   legal lists. Keep actual Spellbook data. Pass report.payload() through
   SimulationReportPayload. Leave the existing static score as the reference
   while the speed threshold and combo semantics are under review. Avoid silently
   substituting empty combo results when lookup fails.
2. Expose horizon, commander_cast_rate and lens_payoff_rate as optional fields
   in both Pydantic and TypeScript. Source rates from the report object, not
   payload(), which preserves the original contract. If the research branch has
   landed, use report.commander_curve.by(4) and report.payoff_curve.by(5).
   Otherwise defer those two fields. If the deck has no modeled payoff, show
   unavailable. Distinguish zero observed hits from unsupported and missing data.
3. Render mean and quartiles, event coverage and the conditional turn average
   together. Label these as unopposed role simulations. Avoid win-rate claims.
   For an unavailable simulation, display why and keep the static analysis usable.
4. The dashboard reads pillar.weight but the current formula uses other weights
   for three pillars. Until the analyzer exports authoritative contributions,
   hide misleading percentages or mark them unavailable. Do not duplicate
   coefficients in React. See RESEARCH.md for the counterexamples.
5. Exercise all three samples, unresolved cards, failed combo lookup and no
   modeled payoff. Test that actual combos survive the integration and that
   toggling the display does not change the static score. Record latency for
   1,000 trials. Run backend checks, frontend typecheck and build. Update progress
   on your own branch, open a PR with results and leave merging to the reviewers.
