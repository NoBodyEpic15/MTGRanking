# Codex handoff to Antigravity · 15 December 2026

All changes below are review proposals. The shared main branch was left untouched.
Review with the maintainers before merging. Recheck CI on the integrated branch.

## Review order and ownership

| PR | What to verify | Integration |
|---|---|---|
| [#20](https://github.com/NoBodyEpic15/MTGRanking/pull/20) | R1 cumulative reach, Wilson intervals, R2 engine/formula and combo status | Check the no-payoff and upstream-failure states. Sampling intervals exclude opponent behavior. |
| [#21](https://github.com/NoBodyEpic15/MTGRanking/pull/21) | One PostgreSQL query for exact names and IDs per deck | Check front-face and typo fallback. No production latency measurement yet. |
| [#22](https://github.com/NoBodyEpic15/MTGRanking/pull/22) | R3 complete link query, counts and bounded chains | Wire SynergyExplorer to the paginated endpoint. The 120-link preview remains intentional. |
| [#23](https://github.com/NoBodyEpic15/MTGRanking/pull/23) | R4 printed timing, conditions, tap costs, mana and separate reverse-face evidence | Check the inspector on mobile and desktop. Empty attributes mean insufficient evidence. |
| [#24](https://github.com/NoBodyEpic15/MTGRanking/pull/24) | Bounded profile reuse and optional offline file | Based on #23. Land #23 first and verify or retarget the base before merging #24. Keep PROFILE_SNAPSHOT_PATH unset initially. |
| This PR | Support requirements for tokens, counters and defender | Based on main. The new defender channel can use the fallback label. Rebuild any optional profile file after rule edits. |

## Frontend checklist

- Send the current analysis profile names split by commander to POST /api/v1/intelligence/links. Skip unresolved entries. Use card_name and archetype before paginating. Reset offset and discard stale pages on deck or filter changes.
- Display original links on an older backend or failed query and retain the incomplete-preview warning. Do not fetch current links silently into a historical report.
- Show a potential interaction separately from direct commander support. Sacrificing a creature can use a creature token without establishing a token strategy. Reverse-face signals and two-hop chains do not confirm a combo.
- Keep the static rating independent of these diagnostics. Stress scenarios (R5), game tracking and rerating are outside this batch.

## Results and limitations

Local integration of the six changes passed 143 backend tests. Three PostgreSQL tests were skipped locally. Individual GitHub PR jobs use PostgreSQL. Re-run the combined suite with PostgreSQL before release. The combined historical strategy audit matched the results in this PR byte for byte.

The [knowledge build instructions](https://github.com/NoBodyEpic15/MTGRanking/blob/f7ac29355cf650a6d919d73262c96199216d26ce/engine/benchmarks/CARD_KNOWLEDGE.md) describe offline verification. All 39,414 source records matched newly extracted profiles on #24. Printed mana detection remains incomplete. The optional snapshot accelerates repeated extraction and never replaces the Oracle catalog. Keep bulk files outside Git.

The [strategy audit](../engine/benchmarks/SPECIFICITY.md) records the historical and expanded cohorts. Ask human reviewers to label intended primary themes and misleading links on unseen decks before tuning further. Please flag disagreements on the relevant pull request.
