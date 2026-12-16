# Oracle mechanics audit · 2026-12-16

Run from engine with Python 3.12 and the December 14 Oracle JSONL gzip.
The [recorded report](mechanics_audit.json) pins the compressed input SHA-256.
No network, database, dashboard or rating changes are involved.

```sh
python -m benchmarks.mechanics_audit oracle.jsonl.gz > audit.json
diff -u benchmarks/mechanics_audit.json audit.json
python -m pytest -q tests/test_mechanics_audit.py
```

## What is actually measured

| Population | Records | Front text | Text strategy signal | Lab compiled effect |
| --- | ---: | ---: | ---: | ---: |
| Oracle | 39,414 | 36,271 | 16,329 | 487 |
| Commander legal | 32,654 | 32,311 | 14,933 | 466 |
| Legal with snapshot EDHREC rank 1–1,000 | 992 | 992 | 391 | 23 |

Rows overlap. Every input normalized. Text signals count at least one front
signal tagged text by fresh profile extraction. Type, keyword, condition and
mana attributes are separate. A compiled effect means at least one rule
from the extended sequencing lab. It can cover one clause of a longer card.
Land entry, role-based ramp and draw, and the dashboard goldfish engine have
other code paths. Neither column measures full-card accuracy or real play.
The two tests can succeed independently. Back signals are counted separately.

## Search for missing semantics

| Front text cue | Legal records mentioning it | Provider on matching line | Matching lab outcome |
| --- | ---: | ---: | ---: |
| Draw | 4,442 | 2,732 | 100 |
| +1/+1 counter | 3,273 | 2,005 | 0 |
| Creature token | 2,718 | 2,307 | 234 |
| Gain life | 1,800 | 1,307 | 114 |
| Sacrifice creature | 1,733 | 412 | 0 |
| Return from your graveyard | 1,197 | 1,074 | 0 |

Counts use one record per cue. The broad search includes reminder text,
opponents, restrictions and replacements. It misses alternate wording.
The profile keeps first evidence per channel. A matching line can contain
several clauses. Zero means no dedicated outcome in this compiler for that
cue. Subtracting these columns would overstate missing capabilities.

## Two small diagnostic sets

The question is whether the front can supply the specified action to its
controller in at least one legal situation. Self-targeting, conditional
actions, all-player sacrifices and intrinsic keyword actions count. Effects
of separate generated objects and pure multipliers are excluded. For example
a Mutagen token can later place counters, a second step beyond its creator.
The Wind Crystal can grant lifelink. Its multiplier alone would not qualify.

- 31 selected contrasts in the script. 30 agreed. Inspiration can target
  its controller and is still missed.
- 60 additional cases, ten per cue sorted by SHA-256 of v1, cue and Oracle ID
  joined with colons. [Labels](mechanics_labels.json) were assigned from
  Oracle wording before comparing these cases to predictions. 54 agreed.
  Six missed actions include four keyword mechanics (outlast, megamorph,
  amass, mobilize), one long graveyard restriction
  and another target-player draw. All 60 were present in this snapshot.
  Future samples can change. Reviewed cases stay pinned by name.

These are developer judgments, awaiting independent review. The second set
has only three negative labels. Neither set estimates overall accuracy.
Do not use these examples as a held-out evaluation after tuning.

## Execution and next steps

The runtime test dispatches a token spell with a draw listener in play.
Two tokens enter and two cards actually move to hand. The Skullclamp profile
identifies draw, but its equipment chain has no compiled effect. The separate
[reference probe](equipment_probe.py) parses a narrow three-line equipment
template without a name check, then traces six board states from the report.
Assume a deployed equipment, legal equip timing and target, enough library,
no marked damage and successful resolution. An optional sacrifice outlet is
available for free only when specified. No full combat, priority or stack.

One toughness yields two draws. A second toughness point, a +1 toughness
buff, insufficient mana or exile replacement yields zero. Sacrificing the
buffed creature after equipping restores the two draws. Zero toughness
is not a sacrifice. This fixture is an expected result for a future runtime
test. It contributes no extra coverage to the table.

Prioritize typed costs, alternatives, actor and target restrictions, then
token stats, modifiers, zone changes and death listeners. Preserve unknown
clauses and attach the original evidence to each rule. Compare against new
unseen cards and negative cases before exposing diagnostics to users.

## Sacrifice choices after the initial audit

The original report in #30 had 473 provider matches on the sacrifice cue.
PR #31 found 517. Three known misses now match (Deadly
Dispute, Buzzard-Wasp Colony and Disturbing Mirth). This is a regression
check on examples used for development. The other changes require review.

The [parser](../app/card_intel/sacrifice.py) groups alternative types into
one decision, preserving actor, cost or resolution timing, optionality and
the original line. Candidate IDs use case-insensitive type sets and must come from
the acting player's already eligible permanents. Other costs, conditions
and mana remain the caller's responsibility. The strategy graph projects
possible roles separately. Both edges can appear for one choice. They
cannot establish simultaneous payment. The sacrifice fallback has been removed. Rebuild optional snapshots.

## Follow-up to the independent review

The #35 extractor found 430 provider matches on the same broad
creature-sacrifice cue. The drop includes valid but unsupported actions
such as multiple-permanent costs. Do not equate fewer signals with improved
accuracy. The actor-aware cases now include Gravelighter. Conditions are
preserved as evidence. A possible role is not a guaranteed activation.

Profiles retain grouped front-face choices and rejected fragments in
sacrifice_choices and unparsed_sacrifices. Five ambiguous other-player
patterns now abstain. A line with a cost and an edict can carry two
distinct actors. Generated-object reminder text stays out of these choices.

The JSON adds card_provider among cards matching each cue. It counts
a provider anywhere on the card's front, including keywords. The earlier
provider column still requires retained text evidence on a matching line.
Draw has 3,313 card providers vs 3,017 same-line matches. Broad cues can
still span unrelated words. The positive-heavy labels are diagnostic only.
Separate face support and a balanced independent evaluation remain open.

## Controller attribution after review #38

The sacrifice cue now has 407 same-line provider matches. Only explicit
controller actions project sacrifice supply and token demand. These can
still carry conditions or one-shot costs. The broader card_provider
measure retains 430 matches because the original labels include possible
participation through shared or self-targetable actions. For example,
Gravelighter retains its each-player choice without an ordinary outlet link.
Opponent-only activation restrictions also remove one draw match.
Neither count estimates precision.

## Draw, life gain and sacrifice review follow-up

Count controller draw after stripping activation costs and trigger conditions.
Lifelink counts when printed or explicitly given to the controller's creatures.
Conditional draw and life-gain replacements need their underlying event, so
they do not produce ordinary resource supply. Target-player and shared draw
remain conservative. The sacrifice cue now has 412 same-line providers and
435 broad matches. The public development suite in PR #43 found 6 false
positives compared with 21 at baseline, with zero regressions. These targeted
cases differ from the blind draw study and do not estimate distribution-wide
accuracy.

## Alternate faces

The Oracle replay finds alternate-face evidence on 819 legal records, up
from 435. Split cards cover Rooms and Aftermath. Adventure, prepare, flip
and double-faced layouts are read face by face. The inspector shows the
alternate evidence separately. The front profile still supplies strategy
links and only uses its own mana cost for a split card. The extractor does
not infer when a graveyard spell can be cast, a door can be unlocked, or a
different face is active.

## Discard costs and linked payoffs

Counting unique Commander-legal names with a front `discard` signal in
`extract_profile` on this Oracle snapshot, supply goes from 1,010
(`8c667a0`) to 1,274, with 278 additions and 14 removals. Most additions
come from recognizing activation costs. The removed lines are ward or an
opponent-only choice. Demand goes from 50 to 42. The removed demands
include Necropotence and reflexive triggers that require a specific
discard instruction. These are counts of emitted evidence, with no claim
of accuracy on the general population.

Bag of Holding keeps the linked return as evidence. Necropotence's
separate exile-from-library ability provides no access to the cards
exiled by its discard trigger. The public gate reports zero regressions.
Focused tests cover the source and payoff separately so the absence of an
incorrect link cannot pass solely because its discard source was missing.
