# Calibration study • December 2026

**Decision.** Display goldfish diagnostics alongside the static result. Defer
replacing the production score. The current score reverses a controlled ranking
at a discontinuity. Neither score has been validated against multiplayer outcomes.

## Reproduction

From engine, run these offline commands with project dependencies installed.

```sh
python -m benchmarks.research --iterations 20000 --turns 10 --seed 61703 > ten.json
python -m benchmarks.research --iterations 20000 --turns 6 --seed 73129 > six.json
python -m benchmarks.research --iterations 20000 --turns 14 --seed 92921 > fourteen.json
```

Source revision be95e62. Each run covers 18 existing fixtures and two one-slot
Blue Farm controls. That is 1.2 million primary trajectories over three horizons.
A second pass pairs each of 14 modifications with its parent. It aligns unchanged
card slots before shuffling with matching seeds, retaining differences caused by
redraws. Paired differences can therefore differ slightly from subtracting the
independently ordered fixture summaries. Intervals describe sampling uncertainty
under the simulator policy only. The fixtures share cards and six command zones.
These runs provide no independent game outcomes.

## 1. What changes the ordering?

Results for ten turns. Columns are analyzer outputs under separate interventions.
Weighted uses the six actual coefficients, without the post-score bonus.
Single pair supplies only the verified Oracle/Consultation line if both are
present and an empty response otherwise. All other columns omit combo lookup.

| Blue Farm fixture | Static | Simulated speed | Weighted | Single pair |
|---|---:|---:|---:|---:|
| Original | 7.64 | 6.40 | 6.40 | 8.18 |
| Consultation to Island | 7.61 | 6.40 | 6.40 | 6.40 |
| Rite of Flame to Island | 7.66 | 6.44 | 6.44 | 8.22 |
| Five cards to Islands | 7.34 | 6.78 | 6.18 | 6.78 |

The five cuts remove Oracle, Demonic Consultation, Tainted Pact, Underworld
Breach and Brain Freeze. Paired T3 mana rises 0.216 (approximate 95% interval
0.207–0.225). Commander availability through T4 rises 4.93 percentage points
(4.59–5.26). Faster mana is measurable. It cannot establish that the list wins
more games. The one-card controls are not interchangeable spells.

**Isolation test.** On the same starting list, vary only the synthetic T3 mean
from 3.30 to 3.31. Speed rounds from 6.99 to 7.00. Power jumps from 6.44 to
7.04 through the five-Game-Changer threshold in analyzer/scoring.py. Removing
the bonus reverses the five-swap result at every tested horizon. Run a shadow
comparison without either post-score bonus before deciding whether to remove
them. No production weights were changed.

**Outcome blindness.** Replace only the declared outcome of the reference pair
with a synthetic card-advantage result and a synthetic ID. Both score 8.18.
This probes classifier sensitivity. The synthetic variant is not a real combo.
The [reference line](https://commanderspellbook.com/combo/742-1295/) requires
both cards and UUB. An exact match does not show the pilot assembled it, paid
mana or resolved it through interaction. Distinguish unknown lookup, no match,
resource generation and game-ending lines. Deduplicate lines sharing a core.
The single-pair intervention is not a complete Spellbook response.

## 2. Why timing needs coverage

| Fixture | Horizon | Hit by T5 | Hit by horizon | Mean turn among hits |
|---|---:|---:|---:|---:|
| Jace | 6 | 32.4% | 61.8% | 5.40 |
| Jace | 10 | 32.3% | 92.0% | 6.22 |
| Jace | 14 | 32.1% | 97.9% | 6.55 |
| Simic | 6 | 3.5% | 9.7% | 5.56 |
| Simic | 10 | 3.7% | 31.5% | 7.48 |
| Simic | 14 | 3.7% | 47.7% | 9.12 |

At six turns the conditional means differ by just 0.16 turns. Reach differs by
52 percentage points. Use a common cutoff. Show the hit fraction with its Wilson
interval, conditional turn and median across all trials. Report no median below
50% coverage. With no tagged payoff, mark the result unavailable. For eligible
lists the event is a played tagged card, not a resolved win condition.

EventCurve stores the first-hit histogram including misses. waiting_turns counts
completed turns without a hit through a fixed horizon H, averaging min(T−1,H).
This discrete [restricted mean](https://prevention.nih.gov/sites/prevention/files/MtG/2024/Uno/MtG-UnoSlides-FINAL-508.pdf)
includes late and unseen events. Compare at the same horizon and same definition
of payoff. Tests verify prefix invariance using identical random streams.

## 3. Reporting contract

TransparentMathDrawer uses the weight attribute. The current analyzer computes
power separately. The discrepancy is independent of the simulator.

| Pillar | Displayed | Applied |
|---|---:|---:|
| Synergy | 22% | 14% |
| Win conditions | 18% | 22% |
| Effective speed | 16% | 20% |

Use a single source of weights and return bonuses as separate contributions.
Verify that displayed components reconstruct the total within rounding. The
research script pins coefficients from be95e62 for this audit only. Recheck
them when the formula changes. Keep bracket expectations distinct from these
numbers, consistent with the [Wizards bracket update](https://www.magic.wizards.com/en/news/announcements/commander-brackets-beta-update-december-14-2026).

## 4. What evidence would justify a new rating?

1. Fix contribution reporting and record missing-data states. Compare current
   static, simulation, and bonus-free predictions on exactly the same deck versions.
2. Build independent sets for control, stax, graveyard, creature, big mana and
   combo strategies. Hold out whole commander families and playgroups. Keep
   mutations with their parents. Freeze the evaluation set before tuning.
3. For each consented match record pseudonymous player and pod IDs, deck version,
   seat order, mulligans, casts, first relevant payoff, targeted removal,
   wipes, recovery, concession and outcome. Separate disconnected games.
4. Compare predicted timing with observed cumulative rates by turn. For eventual
   four-player win predictions require probabilities summing to one, report
   multiclass Brier score and log loss against uniform and static baselines.
   Bootstrap whole playgroups and inspect archetype-specific errors. Treat
   draws separately and publish coverage.
5. Compare external tools only on the same frozen lists with dated outputs,
   independently of training. No advantage over CommanderSalt or EDHPowerLevel
   has been demonstrated. Keep optimization outside the evaluation fold.
