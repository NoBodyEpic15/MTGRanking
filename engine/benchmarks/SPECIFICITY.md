# Commander support and candidate links

Use the [V2 inputs](V2.md#external-reference-audit). The downloaded deck export
had SHA-256 f02b549ac2519bdef90b963da5900545c07ca3dd01fb61600693dbf49e1e471d.
The historical cohort is frozen by set code and deck name from reference_audit.csv.
The full export also yielded nine accepted Secret Lair lists. Do not compare
a 133-list run to a 142-list run. The same set/name can still change with a
different source revision, so pin the inputs too.

From engine run

```sh
python -m benchmarks.strategy_audit oracle.jsonl.gz decks_v2.json --reference > reference.csv
python -m benchmarks.strategy_audit oracle.jsonl.gz decks_v2.json > expanded.csv
```

[Previous reference](strategy_audit.csv) and [updated reference](strategy_specificity.csv)
use the same 695 same-color substitutions. The full baseline was run on ae60936.

| Cohort | Commander themes | Substitutions with a theme | Original higher | Tied | Substitute higher |
|---|---:|---:|---:|---:|---:|
| Historical before | 103/133 | 272/695 | 507 | 164 | 24 |
| Historical after | 103/133 | 265/695 | 511 | 165 | 19 |
| Expanded before | 107/142 | 302/786 | 566 | 194 | 26 |
| Expanded after | 107/142 | 294/786 | 570 | 195 | 21 |

The comparison uses the largest direct support count. Decks and controls are
dependent. Several examples informed the rules. These results cannot establish
independent accuracy, deck strength or win rates.

- A creature-only token replacement requires a creature-token source. A Treasure
  alone is insufficient. Generic creature sacrifice outlets keep their candidate
  links but do not anchor a token strategy through that cost alone. An outlet
  that also makes creature tokens can still qualify.
- Two different cards referring to counters on themselves cannot satisfy each
  other's self-only requirements. This filter uses one retained evidence line
  per direction and can miss alternate abilities on complex cards.
- Abzan Armor moved from tokens to defender with 18 direct supporting names.
  It exceeded all four same-color controls, previously one. Witherbloom
  Pestilence retained aristocrats. Token Triumph still lacks a qualifying
  commander theme and one comparison became a tie.
- A different precon can genuinely fit a commander. The remaining 19 cases
  deserve review before further rule changes.
