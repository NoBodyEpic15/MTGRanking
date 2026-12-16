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
32,654 Commander-legal records yielded 33,500 faces. Of those, 388 had at
least one recognized line and no unknown lines. Another 1,838 were partially
recognized. A mana ability was found on 1,432 faces. 374 have no blocking
text for the lab's current actions, up from 351 after admitting specific
optional activations. These counts measure coverage. The trigger study overlaps this population.

The face parser recognizes the intrinsic mana of a basic land whose printed
face is empty or contains the matching mana reminder. It also recognizes
the standard Equip reminder. Standalone combat keywords stay in the
unparsed text for inspection and allow modeled actions in this combat-free
lab. Replacement effects, target restrictions, cost modifiers, haste and
other unknown abilities continue to block affected boards under the
existing safety guard. Whole scry activations and mana activations that
include self-damage may remain unused while a separate modeled action runs.
The optional abilities stay visible as unparsed and cannot be executed.
For example, Adarkar Wastes can add colorless mana, and its colored mana
plus damage remains outside this model.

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
external sacrifice restrictions. Unknown text outside the documented cases blocks activation for the whole
board. Rejected actions preserve the original board.

A caller can reserve currently available mana for explicit future costs.
The lab uses one mana window until the caller clears the pool or advances
to next_turn. Cast legality is handled by the separate spell lab. Combat,
changing control, full priority, conditional entry rules, general layers
and library depletion are outside this lab. Power is stored for later.
Draws count requested cards. The lab does not move actual cards into hand.
The exile switch is a scenario assumption. All chosen actions resolve without
responses. This limited evaluator must stay out of scoring.

Next separate unsupported text by its possible influence on the current
action. Verify that a restriction like spending mana only on creature spells
cannot silently disappear. Then support multistep costs and spell effects,
with fresh negative tests for triggers, targets and zone changes.
