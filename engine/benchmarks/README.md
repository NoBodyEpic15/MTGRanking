# Step 3 Track B • offline calibration

Run from the engine directory with Python 3.11+ and the project dev dependencies.

```sh
python -m benchmarks.calibrate --check
python -m benchmarks.calibrate --iterations 8192 --seed 701 --check
python -m benchmarks.calibrate --deck jace_polymorph_base --iterations 100000 --seed 20261215
python -m pytest tests/test_goldfish_simulator.py
```

The runner emits JSON on stdout and exits nonzero on a failed check. The default is
1,000 trials per fixture, seed 42, ten turns. Regression tests use the in-memory
sample catalog. No network, card dump, database or API key is required.

## Contract and integration

```python
from app.simulator import Config, GoldfishSimulator, from_resolved
from app.analyzer import SimulationMetricsInput, analyze_deck
from app.lenses import evaluate_deck_with_lenses

evaluation = evaluate_deck_with_lenses(commanders, mainboard)
deck = from_resolved(commanders, mainboard, evaluation)
report = GoldfishSimulator().simulate(deck, Config(iterations=1000, seed=42))
analysis = analyze_deck(commanders, mainboard,
                        simulation_metrics=SimulationMetricsInput(**report.metrics()))
```

Use validated resolved entries. The adapter expands quantities, matches lens adjustments
by canonical name and rejects unresolved cards. The core accepts only immutable values.
The benchmark exercises the analyzer hook. For the API owner, pass report.payload()
to SimulationReportPayload and keep the existing combo lookup when analyzing.
The live endpoint still passes None until that separate change lands.

## Fixture format

Each decks/*.txt contains COMMANDER:, one or two quantity/name lines, a blank line,
Deck and quantity/name lines. Each totals 100 including commanders. Resolution and
Commander validation run before simulation. golden.json maps file stems to exact
lens IDs and bracket values plus inclusive min/max ranges for numeric metrics.
Use names available in the offline catalog. Include a reviewed expectation for
every new list. A failing check should prompt inspection before revising a range.

The 18 decks are related controls. Three base lists come from the dashboard samples.
Each has four perturbations (five spells to Islands, four lands to spells, four
accelerants to Islands, four interaction swaps). Three higher-powered Simic variants
change the commander and add premium interaction and draw. These are six command
zones, not 18 independent observations. Swaps can change multiple roles at once.
The regression ranges were centered on 4,096 trials with seed 42, then checked on
8,192 trials with seed 701. They allow Monte Carlo variation and small score changes.
They are engineering tolerances, not empirical confidence intervals or claims that
the predicted brackets are correct.

## Reading the results

- Shuffle without replacement in batches of at most 4,096. Keep the first seven
  with two to four lands. Otherwise take one free redraw and keep it. The reported
  keep rate measures the first seven. Draw on every turn including T1.
- Screw means fewer than three lands among the kept seven and first five draws.
  Flood means at least seven. These measure land exposure independent of ramp.
- Play one land, preferring untapped. Measure total available mana before spending.
  Report mean and nearest-rank quartiles. Only the front face counts. Tap timing
  uses simple text matching. Recurring mana and land searches add one next turn,
  two for Sol Ring. Activation costs, fetch sequencing, temporary mana, colors,
  conditional sources and card-specific requirements are approximated or omitted.
- Cast the cheapest commander first, then the first affordable payoff, ramp and
  an enabler. Resolve ties by hand order. Discounted payoff costs require the
  commander plus a played enabler. Other discounts require the commander.
  Round costs up and allow normal hard casting. A payoff is a lens-tagged spell
  played under this policy. No opponent, stack, combat, tutors or bonus draws.
- Turn averages condition on success. Always inspect the event rates as well.
  A missing event yields None. Colors and combo assembly are unmeasured and
  remain None. The current analyzer hook cannot consume the two event rates.
  Proposed follow-up: expose those rates and the horizon before scoring speed.
  If only 10% of hands succeed, their mean turn cannot represent all hands.

## Counterexample to keep visible

At 8,192 trials and seed 701, cedh_blue_farm_base scores 6.41 and averages
3.15 mana on T3. The more_land variant removes Oracle, Consultation, Tainted
Pact, Breach and Brain Freeze, yet scores 6.79 and averages 3.36. The offline
runner has no Spellbook response. Do not interpret that change as an upgrade.
Track exact lines and prerequisites separately from mana and verify scoring with
and without cached combos. Keep ruleset compliance separate from play strength.

For future calibration, hold out whole commander families, compare paired changes
on matching seeds and card positions, and check against observed play logs.
Record outcomes after removal and wipes separately from unopposed speed.
Do not optimize a deck against the same trials used to claim an improvement.
