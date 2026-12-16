# Executable permanent abilities v1

The [face parser](../app/card_intel/mechanics.py) produces costs, one typed
effect per supported ability and original text. The [action lab](../app/simulator/mechanics_lab.py)
uses those values directly. No card name determines behavior. IDs distinguish
copies. The caller chooses a face and the lab never combines faces.

This is an isolated experiment. Dashboard simulation, scoring, profile caches,
and the blind draw study remain independent.

## Reproduce

From engine with the December 14 Oracle snapshot and Python 3.12:

```sh
python -m benchmarks.mechanics_lab oracle.jsonl.gz > replay.json
diff -u benchmarks/mechanics_lab.json replay.json
python -m pytest -q tests/test_mechanics_lab.py
```

[Recorded output](mechanics_lab.json) includes the compressed file hash.
32,654 Commander-legal records yielded 33,500 faces. Of those, 357 had at
least one recognized line and no unknown lines. 1,704 were partially
recognized. A mana ability was found on 1,422 faces, including 325 with
no unknown lines. These are counts of text matches. They do not measure
rules correctness, strategic value or the fraction of games simulated.
Do not add these totals to the trigger study. The scopes overlap.

## Reading the traces

The six equipment probes reparse actual Oracle text, then compare draws
and event order against the earlier independent reference implementation.
The bonus is reflected in starting toughness. In the outlet case the lab
also resolves Ashnod's Altar and checks its two colorless mana separately.
This is a regression test against a prior model, not independent human validation.

- Equip a one-toughness creature. Zero toughness moves it to the graveyard.
  Last known attachment triggers two draws. No sacrifice cost was paid.
- With two toughness the creature survives. An explicit sacrifice can now
  create mana and trigger the draw. Exile replacement prevents the death
  trigger while preserving payment of a sacrifice cost.
- In the mana sequence, Sol Ring pays for Mind Stone's second ability.
  The Stone leaves the battlefield and one card is counted. An already
  available Llanowar Elves and Arcane Signet add green and blue. The final
  pool contains one colorless, one green and one blue.

## Boundaries for callers

Only pass normalized faces and legal starting positions with one controller.
Use enter for an already resolved permanent. Use activate with a source ID
and zero-based ability index. Supply a legal sorcery window for equip.
The caller supplies current positive toughness before equipment, sickness
for existing objects, target legality beyond the checked types, and any
external sacrifice restrictions. Unknown lines block activation for the
whole board. Rejected actions preserve the original board.

Colored and explicit colorless costs are reserved first. Eligible restricted
units go first on ties and generic payments. The remaining unrestricted pool
uses its original order. This heuristic does not optimize future plays.
The caller clears both pools when leaving a mana window. next_turn does so
automatically. pay_printed_mana spends only the printed component, without
casting or resolving a spell. Taxes, alternate costs, hybrid costs, X,
land searches, combat, a priority stack and library depletion remain outside
the model. Draws count requested cards. Exile is a scenario assumption.

## Spending restrictions

32 faces have a recognized spending restriction, eight have no remaining
unknown lines. Unknown qualifiers block execution. Each unit retains its
restriction in Board.restricted. Board.pool contains unrestricted units only.
The checks distinguish the ability source from its target. A creature-only
source cannot even pay generic mana for a noncreature spell.

Real Oracle probes pay for Llanowar Elves with Ancient Ziggurat and activate
Mind Stone with Omen Hawker. Both fail to pay for Sol Ring. The previous
equipment and mana checks still run. No score or dashboard path changes.
Next model explicit mana windows and turns with multiple legal payment plans.
