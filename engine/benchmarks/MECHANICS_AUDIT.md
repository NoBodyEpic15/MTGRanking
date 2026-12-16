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
| Oracle | 39,414 | 36,271 | 16,833 | 487 |
| Commander legal | 32,654 | 32,311 | 15,358 | 466 |
| Legal with snapshot EDHREC rank 1–1,000 | 992 | 992 | 396 | 23 |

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
| Draw | 4,442 | 3,018 | 100 |
| +1/+1 counter | 3,273 | 2,004 | 0 |
| Creature token | 2,718 | 2,301 | 234 |
| Gain life | 1,800 | 1,490 | 114 |
| Sacrifice creature | 1,733 | 473 | 0 |
| Return from your graveyard | 1,197 | 1,075 | 0 |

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

- 31 selected contrasts in the script. 29 agreed. Inspiration can target
  its controller and Deadly Dispute can sacrifice a creature.
- 60 additional cases, ten per cue sorted by SHA-256 of v1, cue and Oracle ID
  joined with colons. [Labels](mechanics_labels.json) were assigned from
  Oracle wording before comparing these cases to predictions. 51 agreed.
  Nine missed actions include four keyword mechanics (outlast, megamorph,
  amass, mobilize), three sacrifice patterns, one long graveyard restriction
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
