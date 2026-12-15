# R4 card inspector attributes

These fields use the existing optional TypeScript contract. They describe printed
abilities. Empty lists and null represent insufficient evidence. No new fields
enter the rating, simulation or combo detection.

- colors_produced lists direct mana symbols, basic land types and selected
  unrestricted color choices. Conditional colors such as the commander's
  identity can remain unknown. Mana costs and quoted Treasure abilities
  are excluded. This list cannot establish whether a cost is payable.
- activation_speed summarizes recognized ability timing, including triggers
  and keyword abilities. It does not classify the timing of casting the card.
  Other restrictions and unmodeled abilities may be present.
- summoning_sick_relevant is populated for printed creatures with a recognized
  tap or untap activation cost. Printed haste can override it. The field says
  nothing about whether an attack is currently legal.
- conditions contains matched excerpts. Review the complete rules text to
  resolve scope or dependencies.
- For modal and transforming cards with usable face records, the primary
  signals come from the front. Back-face signals are separate and only for
  inspection, including explicit mana channels. Costs, transformations and
  eligibility to play the reverse face are outside the graph.

## Coverage check

Using the [Oracle snapshot from V2](V2.md#external-reference-audit), run
`python -m benchmarks.profile_audit oracle.jsonl.gz` from engine.

Of 39,414 records, 24,206 had a timing classification, 4,046 had condition
excerpts, 2,067 had a tap-cost assessment and 441 had back-face signals.
These are coverage counts. There is no independent timing or condition label set.

Direct mana appeared on 2,074 records. Scryfall listed produced_mana for
2,816 records. On 796 records, at least one listed type was absent from our
output. Indirect, conditional and reverse-face production can differ by design.
Artist Alley was the only record with an additional detected type. The printed
tap ability specifies colorless mana. The discrepancy counts are asymmetric
and cannot serve as accuracy estimates. Recheck both directions on updates.
