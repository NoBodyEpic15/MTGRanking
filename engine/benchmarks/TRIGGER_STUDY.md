# Sequencing lab · first resolved trigger paths

This offline experiment asks whether an ordering heuristic can produce more
observed interactions by turn eight under the same payment and effect model.
No API, power formula or default dashboard simulation changes.

## Reproduce

Use the [V2 Oracle and taw inputs](V2.md#external-reference-audit). The deck
export used here has SHA-256 f02b549ac2519bdef90b963da5900545c07ca3dd01fb61600693dbf49e1e471d.
The expanded export had 142 accepted precons including Secret Lair. The study
includes the 39 with at least one recognized persistent trigger. An eligible
deck might have no modeled way to fire it. The other 103 are outside this
comparison. Use Python 3.12 and the engine dev dependencies.

```sh
python -m benchmarks.trigger_study oracle.jsonl.gz decks_v2.json --seed 61703 --trials 512 > result.csv
python -m benchmarks.trigger_study oracle.jsonl.gz decks_v2.json --replay "Quick Draw" --trial 32
python -m benchmarks.trigger_study oracle.jsonl.gz decks_v2.json --replay "Raining Cats and Dogs" --trial 180
```

A replay emits each policy's spell order and the actual trigger paths, including
the matched text and effect amounts. Add --wipe 5 to replay the disruption.

## What changed

Both pilots use the same event-enabled cards, costs, mulligan, single-land
choice and initial random stream keyed by seed and trial. The comparator
follows the existing role priorities plus a fallback for recognized effects.
The planner can put one or two relevant cards before the first affordable
spell, keeping that spell in the plan. It assigns distinct sources to all
colored requirements before paying generic costs and commander tax.
It does not inspect hidden draws or the wipe schedule. Later draws can diverge.

Cast triggers fire before the incoming permanent enters. Simple effects can
create a fixed number of creature tokens, draw cards, gain life or record damage
or life loss to each opponent. Creature-entry listeners see tokens. Tokens
are never cast. Some life gains can trigger another effect. The compiler
matches a narrow set of complete Oracle lines. Unsupported clauses are skipped.

Quick Draw trial 32 casts Third Path Iconoclast ahead of Midnight Clock on
turn four and gains one Soldier. Raining Cats and Dogs trial 180 casts Kitt
Kanto with Oketra's Monument and Impact Tremors present. One Warrior,
Kitt and one Citizen generate three separate damage events. Both policies
capture that sequence.

## Results

[Raw counts by deck and scenario](trigger_study.csv). Each row below compares
19,968 paired starts. A hit is at least one fired effect with two distinct
card names in its path. A chain requires three. The late column counts starts
with a hit on turns six through eight, including starts with earlier hits.

| Scenario | Greedy hits | Planned hits | Changed order | Gained / lost hit | Late hits, greedy / planned |
|---|---:|---:|---:|---:|---:|
| Uninterrupted | 2,864 (14.34%) | 3,001 (15.03%) | 452 | 137 / 0 | 2,680 / 2,743 |
| Wipe after turn five | 2,402 (12.03%) | 2,608 (13.06%) | 475 | 206 / 0 | 1,684 / 1,758 |

Both policies cast a commander by turn four in 12,736 starts in each scenario.
Only six starts per scenario produced a three-name chain with either policy,
all in Raining Cats and Dogs. There was no measured three-card improvement.
The same starts recur across scenarios. Treat the results as descriptive.
Ordering directly optimizes related effects. A hit can have little gameplay
value, and higher hit rates cannot establish win rates or deck strength.

## Boundaries for review

The pilot inherits approximate mana sources, ramp, tutor choices and casting
eligibility. It assumes spells resolve. It cannot verify all targets, extra
costs, replacement effects, variable token counts or competing stack orders.
The wipe clears the pilot's creature/commander board and tokens regardless
of protection. Separate noncreature listeners survive. Damage is logged only.
Tokens have no combat, sacrifice or mana behavior. A late hit can involve a
surviving permanent, so it is insufficient to measure recovery.

Keep the UI scenario marked experimental and disconnected until broader
archetype coverage, timing checks and independent gameplay validation exist.
