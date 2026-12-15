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

## Commander requirements (V3)

Event channels include dice, surveil, energy, convoke and turning cards face up.
Printed eligibility accounts for creature type, color, mana value and exclusions
such as Equipment or Auras. The type evidence for multicolored and mana-value
filters includes the relevant printed values. An eligible card may still need
to reach a particular zone or satisfy timing and payment requirements.

For full-party requirements the graph checks whether four distinct card names
can cover Cleric, Rogue, Warrior and Wizard. Leaders may participate. A multiclass
creature fills at most one position. Individual links survive incomplete coverage.
Party matching considers printed roles only. It can miss changelings, tokens
and type changes. It does not simulate simultaneous battlefield presence.

## Reproduce the specificity check

Use the [same inputs and exclusions as V2](V2.md#external-reference-audit).
Run from engine and compare the output to [the recorded rows](strategy_audit.csv).

```sh
python -m benchmarks.strategy_audit oracle.jsonl.gz decks_v2.json > audit.csv
```

Of 133 accepted decks, 103 had a commander theme, 24 only other themes and
6 neither. For each original command zone, substitute every other accepted
mainboard with the same commander color identity, excluding overlaps with
the original commanders in either zone. Seven lists lacked eligible controls.
These synthetic pairs can differ in deck size and may share genuine themes.

Of the 126 eligible originals, 97 had commander themes. Of 695 directed
substitutions, 272 still had one. Compare the largest direct support count
across themes, taking zero for no match. The original exceeded the alternative
507 times, tied 164 times and fell below it 24 times. CSV wins, ties and losses
refer solely to this support comparison. Larger color groups contribute more
pairs. Pairs are dependent and these decks informed rule development.

Compared with [the prior audit](https://github.com/NoBodyEpic15/MTGRanking/blob/074e07e978e0d5933cca91ed66558bd8091b4f55/engine/benchmarks/strategy_audit.csv),
24 more lists reached a commander theme. Substitution hits also rose from 215
to 272, so a binary match alone is weak evidence. Giving every eligible deck
equal weight by averaging wins divided by controls across the 126 rows raises
the original-board advantage from 54.49% to 73.54%. Losses remain 3.71%.
The remainder are ties. These figures describe within-sample discrimination.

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

## R3 link query

POST /api/v1/intelligence/links with the canonical names in the current
analysis profiles, partitioned by commander. Omit unresolved names.
Use the full double-faced card name. This route uses the current catalog
and rules, so it cannot reconstruct a historical analysis exactly.

```json
{
  "commanders": [],
  "mainboard": ["Sol Ring", "Arcane Signet"],
  "card_name": "Sol Ring",
  "offset": 0,
  "limit": 200
}
```

The example illustrates an empty match. An optional archetype accepts a family
key such as counters. The API filters before slicing. Offset defaults to zero,
limit to 200 and the maximum is 500. Increase offset by the page length until
total_matching_links is reached. Use the same input for each page. Unknown
names and out-of-deck focus cards return HTTP 422. No simulation or external
combo lookup runs here.

The original edge_count counts distinct directed name pairs. The new
untruncated_edge_count counts channel-specific links and truncated_link_count
counts those omitted from the 120-link preview for that family. Unclassified
links can exist outside the published themes.

Each two_hop_chains entry is a directed triple of distinct names with one edge
on this page. The other edge can be outside the page or focus filter. Both
respect the archetype filter. Deduplicate triples across pages. At most 200
are returned per page with chains_truncated indicating overflow. They describe
potential relationships only. Fetch both links for channel evidence before
showing an explanation. The endpoint does not establish a playable combo.
