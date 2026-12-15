# Does planning the next land drop improve commander timing?

Both pilots use the same spell priorities, trigger rules and shuffled start.
The baseline breaks land ties using the existing sequencing policy. The planner
compares distinct land options using only visible cards. It favours a payable
commander now, then next turn, then the best role priority now and next turn.
Equal forecasts keep the baseline choice. A forecast considers one spell per
turn and approximates ramp. Draws, extra spells and board changes can invalidate
it. A missed early cast is counted even when another start improves.

Both pilots can cast a landfall listener before a land drop and use the same
expanded rules for landfall, artifacts and enchantments entering. Checklands
inspect land types on the board, reveal lands inspect the remaining hand.
Fast, slow, basic-count and opponent-count conditions use modeled state with
three opponents. Unknown conditions retain the adapter default. These are
selected Oracle patterns. Only 51 of 142 decks have a recognized persistent
listener (39 in the earlier study). Coverage alone says nothing about firing.

## Reproduction

From engine use the [same Oracle and deck export](TRIGGER_STUDY.md#reproduce).
The default is 128 paired starts per accepted deck, through turn eight.

```sh
python -m benchmarks.horizon_study oracle.jsonl.gz decks_v2.json --seed 61703 > first.csv
python -m benchmarks.horizon_study oracle.jsonl.gz decks_v2.json --seed 41809 > repeat.csv
```

Compare with [first](horizon_study.csv) and [repeat](horizon_repeat.csv).
Each cell below shows baseline → planner, with 18,176 pairs per column.

| Starts with event | 61703 | 41809 |
| --- | ---: | ---: |
| First commander cast by T4 | 11,504 → 12,133 | 11,709 → 12,354 |
| First commander cast by T8 | 16,745 → 16,751 | 16,890 → 16,897 |
| Resolved path with at least two distinct names | 1,134 → 1,132 | 1,169 → 1,167 |
| Resolved path with at least three distinct names | 0 → 0 | 10 → 10 |
| Landfall triggered | 356 → 355 | 391 → 390 |

Seed 61703 gained 688 early casts and lost 59 (+3.46 percentage points).
101 lists improved, 39 tied and two declined. Seed 41809 gained 686 and lost
41 (+3.55 points), with 97 improved, 43 tied and two declined. The changed_land
column counts planned starts where at least one choice differed from the local
baseline in the same position.

Most of the difference disappears by T8. An earlier commander can compete
with other plays. There is no measured improvement in triggered interactions.
The repeated seed experiment uses the same lists and reuses trial keys across
decks. These are descriptive timing results on precons. They do not measure
wins, opponent responses or the value of prioritizing a particular commander.
Keep this pilot offline pending disruption tests and broader trigger coverage.
