# Spell costs, counters and resolution

The [compiler](../app/card_intel/spells.py) accepts a small set of complete
single-face instant and sorcery templates. It retains the original text
and ordered effects. The [action lab](../app/simulator/spell_lab.py) uses
the existing permanent engine for mana restrictions, attachments, death
and activation. Nothing in the dashboard or scoring path calls this lab.

## Reproduction

From engine on Python 3.12 with the December 14 Oracle JSONL gzip:

```sh
python -m benchmarks.spell_lab oracle.jsonl.gz > replay.json
diff -u benchmarks/spell_lab.json replay.json
python -m pytest -q tests/test_spell_lab.py
python -m benchmarks.mechanics_lab oracle.jsonl.gz > permanent.json
diff -u benchmarks/mechanics_lab.json permanent.json
```

[Recorded replay](spell_lab.json) pins the input hash. Of 6,753 legal records
with an exact Instant or Sorcery type line and no separate faces, 148 matched.
The 31 untargeted spells each have a [development fixture](spell_cases.csv) with starting mana, one
chosen payment and expected draw and token counts. Each cast branches into
a countered and a resolved outcome. These 62 checks cover selected wiring
and resource changes. The cases were written after inspecting the cards.
They do not estimate general accuracy. Compare compiled_names with
paired_checks when adding new templates.

## One sequence on actual Oracle input

Start with Runeclaw Bear, Skullclamp, one white, one black and three colorless
mana in the same main phase. Resolve Raise the Alarm, equip the Bear, then
sacrifice it for Deadly Dispute. The two Soldiers remain. The library order
is fixed and includes Village Rites as the third card.

| Checkpoint | Cards drawn so far | What remains |
| --- | ---: | --- |
| Dispute cast | 0 | All five mana spent, Bear gone, draw trigger above spell |
| Counter Dispute and resolve trigger | 2 | Two Soldiers, no Treasure |
| Instead resolve trigger and Dispute | 4 | Two Soldiers and a Treasure |
| Spend Treasure for black and sacrifice a Soldier to Village Rites | 6 | One Soldier, no Treasure |

These are gross draws, including the independent equipment trigger.
Both outcomes branch from the same paid state. Each token has its own
ID. The sacrificed token can trigger a death ability, then disappears
without leaving a card in the graveyard.

## Limits

Consult [Magic Comprehensive Rules](https://magic.wizards.com/en/rules)
601.2, 603.3 and 701.6b (November 6, 2026) for the modeled timing.
A single controller supplies legal starting positions, priority, phase,
pre-generated mana and explicit actions. The library starts at index zero,
the stack resolves last in first out. A counter is injected as an external
outcome. The lab does not model its source, cost or likelihood. No multi-target spells,
copies, flashback, arbitrary cast triggers, cost modifiers, simultaneous
opponent actions or general replacement system. The board exile switch
applies to battlefield departures. Activated abilities remain atomic and
require an empty stack through use_permanent. Only draw triggers on equipped
creature deaths are queued. Their order is fixed. No combat or token color
checks. Unsupported spell bodies abstain in full. An unsupported face can
still be a drawn or discarded card. No private validation data is used.

## Single-target extension

The [selector](../app/card_intel/targeting.py) checks type combinations
before payment and again on resolution. The spell holds a reference to
the incarnation of the chosen permanent. enter creates a new identity
even if a slot is reused. Changing a permanent with dataclasses.replace
preserves that identity. These references only work in memory.

The [fixture table](target_cases.csv) was derived from this snapshot's
Oracle wording during development. It covers 37 destroy, 19 exile, 10
return and 51 temporary power/toughness effects. Nineteen have a subsequent
draw instruction. The [runner](target_replay.py) tries eight type profiles
per spell, including artifact creatures and artifact lands. It rejects 620
pairs before payment. For each of 316 valid pairs it checks resolution,
countering, a missing target and a replacement in the same slot. The last
two are injected board states. Fixtures are regression checks, not blind labels.

An illegal sole target skips the entire spell including later draws. A
legal target can be sacrificed while paying costs. Its loss never refunds
mana. Destruction happens during resolution, while zero toughness is checked
after the spell finishes. Call cleanup to expire temporary modifiers and
resolve any resulting triggers before advancing. See the [rules](https://magic.wizards.com/en/rules)
400.7, 608.2b, 608.2n and 704.3.

Only controller-owned permanents are in the lab. No opponent simulation,
protection, indestructibility, combat damage, color filters or control changes.
Unrecognized restrictions and unsupported extra clauses cause abstention.
This is isolated from live scoring. Run tests/test_targeting_lab.py for
response chains, cleanup, token movement and negative cases.
