# Commander strategy evidence

The optional intelligence field on POST /api/v1/analyze explains candidate themes.
It has no effect on power, bracket, lens payoffs or game outcomes. It is null for
inputs over 100 entries. Unresolved names appear in skipped.

## How to read the graph

Each card has a profile. A directional link joins a provider to a different
card using the same channel. For example, a creature token can feed a sacrifice
outlet. That outlet can enable a death trigger. Each link carries the channel
needed to find both original evidence lines in profiles. A Treasure alone
cannot feed that creature outlet.

Each qualifying commander needs at least three different mainboard neighbors
in a family. Commander supply counts only for selected actions, so an incidental
creature type alone cannot anchor a theme. Other themes need six distinct
mainboard participants and two recipients. These thresholds are provisional.
Direct support is the union across qualifying commanders. Support includes all
mainboard participants. Strategies sort by direct count, then total support,
then name. Counts treat a name once regardless of quantity. Family edge counts
collapse duplicate directed pairs. Total links retain different channels.
Only the first 120 links are returned, with commander links first.

The rules use front-face types, selected keywords and text patterns. They can
miss wording variants, conditional restrictions, token subtypes and alternate
faces. Retain the full evidence line when reviewing timing and restrictions.
A link alone establishes neither simultaneous availability nor a legal combo.

## Reproduce the specificity check

Use the [same inputs and exclusions as V2](V2.md#external-reference-audit).
Run from engine and compare the output to [the recorded rows](strategy_audit.csv).

```sh
python -m benchmarks.strategy_audit oracle.jsonl.gz decks_v2.json > audit.csv
```

Of 133 accepted decks, 79 had a commander theme, 41 only other themes and
13 neither. For each original command zone, substitute every other accepted
mainboard with the same commander color identity, excluding overlaps with
the original commanders in either zone. Seven lists lacked eligible controls.
These synthetic pairs can differ in deck size and may share genuine themes.

Of the 126 eligible originals, 73 had commander themes. Of 695 directed
substitutions, 215 still had one. Compare the largest direct support count
across themes, taking zero for no match. The original exceeded the alternative
369 times, tied 302 times and fell below it 24 times. CSV wins, ties and losses
refer solely to this support comparison. Larger color groups contribute more
pairs. Pairs are dependent and these decks informed rule development.

Timeless Wisdom illustrates the problem. It gets a commander match with all
ten substitute boards, yet its own support count exceeds all ten. Generic draw
can rank ahead of cycling. Review theme ordering and missed decks such as
Party Time against independent human labels before introducing score changes.
This audit measures coverage and sensitivity. Accuracy and win prediction
remain untested.

## Dashboard handoff for Antigravity

Use DeckAnalyzeResponse.intelligence to show commander themes separately from
other candidates. Display direct_support and let users expand a link to read
the provider and recipient evidence by name, direction and channel. Indicate
truncated links and skipped cards. Hide the panel for older responses. Show
an empty result as insufficient evidence. Keep these experimental signals
separate from the power rating.
