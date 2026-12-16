# Independent Review of PR #30 & PR #31 — Card Understanding Mechanics & Typed Sacrifice Choices

- **Reviewed Baseline Commit (`main`):** `ca2e2b6900a62cfdbcf6588e6ffcfcb4fd2dac80`
- **PR #30 (`feat/oracle-mechanics-audit`):** commit `8de3bd0623e1fa39d74b2ad0c2e4823d65b41e4a` (merged `0405bac58d8bed98b5e1f4e4ef025b63478953bd`)
- **PR #31 (`feat/typed-sacrifice-choices`):** commit `439039787e79bde8a0f8a7453877bcffba1f76b3` (merged `ca2e2b6900a62cfdbcf6588e6ffcfcb4fd2dac80`)
- **Reviewer Role:** Independent validation (Antigravity); parser, simulator, scoring, API, and UI code left untouched.

---

## Executive Summary

PR #30 established a much-needed reproducible audit separating text cues, strategy signals, compiled lab effects, and isolated equipment scenarios, and PR #31 introduced a clean `Sacrifice` dataclass in [`sacrifice.py`](../../engine/app/card_intel/sacrifice.py) that deduplicates alternative permanent types in `candidates()`.

However, running live adversarial tests against `main` (`ca2e2b69`) uncovered **four systemic defect classes** that undermine trust in the card-understanding pipeline before R5 or scoring calibration:

1. **Silent Fallback Bypass in [`signals.py`](../../engine/app/card_intel/signals.py):** When `parse_sacrifice()` intentionally declines unsupported, conjunctive, optional, or qualified costs (`None`), [`extract_profile()`](../../engine/app/card_intel/signals.py) immediately falls through to coarse `SUPPLY_RULES` regexes on the same sentence—undoing PR #31's safety guards and fabricating controller sacrifice outlets.
2. **Opponent / Other-Player Attribution Errors:** Five distinct non-controller phrasing families bypass `OTHER` in `signals.py` and attribute opponent or defending-player sacrifices to the controller; meanwhile `parse_sacrifice()` misses `each_player` (*Gravelighter* / *Innocent Blood*), `target_player` (*Diabolic Edict*), triggered opponent edicts (*Grave Pact*), and `"Any player may activate this ability."` suffixes.
3. **Flat Channel Projection & Case Sensitivity:** `Sacrifice.candidates()` correctly keeps one permanent satisfying `"artifact or creature"` (`{"servo"}`) when given lowercase sets, but returns `[]` on Title-Case Scryfall types and is completely thrown away before hitting `Profile.signals`, where one choice expands into unrelated `sacrifice_*` / `*_token` edges and drops `enchantment` / `land` entirely.
4. **Audit Tooling & Sample Bias in PR #30:** `mechanics_audit.py`'s `observe()` misreports `Cycling` and keyword-preceded lifegain as `provider: False`, includes cross-clause false mentions in `CUES["sacrifice_creature"]`, and evaluates a `57:3` (`true:false`) sample in `mechanics_labels.json` with boundary inconsistencies (*The Wind Crystal*, self-recursion cards).

---

## 1. Who Pays (`actor`) & Opponent Action Attribution

All cases below were executed directly against `parse_sacrifice()` and `profile()` on `main` (`ca2e2b69`).

| Case / Clause | `parse_sacrifice()` Result | `profile()` Controller Signal Emitted | Verdict |
| --- | --- | --- | --- |
| `"Target opponent may pay {2} or sacrifice a creature."` | `None` | `('sacrifice_creature', 'provides')`, `('creature_token', 'uses')` | **Reproducible Bug:** Opponent choice misattributed to controller |
| `"Each opponent loses 3 life unless they pay {2} or sacrifice a creature."` | `None` | `('sacrifice_creature', 'provides')`, `('creature_token', 'uses')` | **Reproducible Bug:** `"unless they ... or sacrifice"` bypasses `OTHER` |
| `"Defending player may sacrifice a creature."` | `None` | `('sacrifice_creature', 'provides')`, `('creature_token', 'uses')` | **Reproducible Bug:** `Defending player` missing from `OTHER` |
| `"Its controller may sacrifice a creature."` | `None` | `('sacrifice_creature', 'provides')`, `('creature_token', 'uses')` | **Reproducible Bug:** Permanent's controller != card controller on Auras |
| `"Enchanted creature's controller may sacrifice a creature."` | `None` | `('sacrifice_creature', 'provides')`, `('creature_token', 'uses')` | **Reproducible Bug:** Opponent permanent controller misattributed |
| `"{1}, Sacrifice a land: Draw a card. Any player may activate this ability."` | `Sacrifice(actor='controller', timing='activate', kinds=('land',))` | `draw: provides` | **Reproducible Bug:** Shared activation restriction `"Any player may activate"` discarded |
| `"{B}, Sacrifice a creature: Each opponent sacrifices a creature."` | `Sacrifice(actor='controller', timing='activate', kinds=('creature',))` | `sacrifice_creature: provides` | **Partial Loss:** Controller cost captured, opponent edict dropped |
| `"When this creature enters, draw a card if a creature died this turn. Otherwise, each player sacrifices a creature of their choice."` (*Gravelighter*) | `None` | Only `draw`, `blink` (no sacrifice signal) | **Miss vs Rubric:** PR #30 rubric counts all-player sacrifices, but `each_player` is unsupported |
| `"Each player sacrifices a creature."` (*Innocent Blood*) | `None` | Type signals only (no sacrifice signal) | **Miss:** `each_player` missing in both `sacrifice.py` and `signals.py` |
| `"Target player sacrifices a creature."` (*Diabolic Edict*) | `None` | Type signals only (no sacrifice signal) | **Miss:** `target_player` (self-targetable) unsupported |
| `"When this creature enters, each opponent sacrifices a creature."` / `"Whenever a creature you control dies, each opponent sacrifices a creature."` (*Grave Pact*) | `None` | `sacrifice_creature: uses` on *Grave Pact*, no `Sacrifice(actor='each_opponent')` | **Miss:** Opponent patterns in `PATTERNS` only match bare lines without `When` / `Whenever` prefixes |

**Root Cause:**
1. In `signals.py`, `OTHER` (lines 197–200) requires the acting noun (`target opponent`, `each opponent`, `they`, etc.) to appear *immediately* before `(may )?(sacrifices?|...)`. Punisher templates (`pay {2} or sacrifice`), `unless they ...`, `Defending player`, and `Its/Enchanted creature's controller` miss `OTHER`, so the fallback regex `SUPPLY["sacrifice_creature"]` matches unconditionally.
2. In `sacrifice.py`, `PATTERNS` lines 47–48 only allow `each_opponent` / `target_player` when matched from line start (`pattern.match`), missing ETB/dies triggers and asymmetric edicts following a colon.

---

## 2. Optionality (`optional`) & Fallback-Regex Bypass

In [`engine/tests/test_sacrifice_choices.py`](../../engine/tests/test_sacrifice_choices.py), `test_typed_parser_declines_unsupported_actions` asserts that `parse_sacrifice()` returns `None` on guarded clauses like `"pay {4} or sacrifice an artifact or creature"`, `"Sacrifice an artifact and a creature"`, and `"Sacrifice a creature with flying"`. However, in production extraction (`signals.py` lines 343–388), `parse_sacrifice()` returning `None` **does not abort extraction**—execution immediately falls through to `SUPPLY_RULES`:

| Clause Tested | `parse_sacrifice()` | `profile()` Result | Why This Is Dangerous |
| --- | --- | --- | --- |
| `"As an additional cost to cast this spell, pay {4} or sacrifice an artifact or creature."` | `None` | `sacrifice_artifact: provides`, `artifact: uses`, `artifact_token: uses` | **Silent Corruption:** Drops both `sacrifice_creature` AND the non-sacrifice `{4}` optional payment |
| `"Sacrifice an artifact and a creature: Draw a card."` | `None` | `sacrifice_artifact: provides`, `artifact: uses`, `draw: provides` | **Silent Corruption:** Drops `creature` requirement and treats simultaneous `AND` cost as artifact-only |
| `"Sacrifice a creature with flying: Draw a card."` | `None` | `sacrifice_creature: provides`, `creature_token: uses`, `draw: provides` | **Silent Corruption:** Emits unrestricted sacrifice outlet ignoring `"with flying"` restriction |
| `"Sacrifice two creatures: Draw two cards."` | `None` | `sacrifice_creature: provides`, `creature_token: uses`, `draw: provides` | **Cardinality Loss:** Multi-body cost collapsed to single-sacrifice signal |
| `"At the beginning of your end step, you may sacrifice an artifact, creature, enchantment, land, or planeswalker."` (*Braids, Arisen Nightmare*) | `None` | `sacrifice_artifact: provides`, `artifact_token: uses`, `artifact: uses` | **Partial Truncation:** Rejects 5-way optional choice in typed parser, then regex matches only `"an artifact"` |
| `"When this creature enters, sacrifice a creature."` (mandatory ETB) | `None` | `sacrifice_creature: provides`, `creature_token: uses` | **Missing Mandatory Flag:** `sacrifice.py` resolution patterns only allow `"You may sacrifice"` |
| `"As an additional cost to cast this spell, you may sacrifice a creature."` (optional cast) | `None` | `sacrifice_creature: provides`, `creature_token: uses` | `optional=False` if missed by `parse_sacrifice`; `sacrifice.py` `cast` prefix lacks optional `"you may"` |
| `"{X}, Sacrifice ..."`, `"{W/B}, Sacrifice ..."`, `"Pay 1 life, Sacrifice ..."`, `"Sacrifice a creature, {T}: ..."` | `None` | Fallback regex fires (varies by noun) | Common activated cost prefixes (`{X}`, hybrid pips `{W/B}`, life payment, post-sacrifice `{T}`) fail `parse_sacrifice` |

**Core Observation:** Running both a conservative structural parser *and* an unguarded greedy regex fallback on the same sentence means the system achieves **the lowest common denominator precision**—any edge case the typed parser wisely abstains on is immediately polluted by regex false positives.

---

## 3. One Permanent Satisfying Alternative Types (`candidates` & Graph Projection)

### What PR #31 Gets Right
- [`Sacrifice.candidates(available, source_id=...)`](../../engine/app/card_intel/sacrifice.py#L21-L31) evaluates `not types.isdisjoint(self.kinds)` per permanent ID and respects `another=True` across all listed kinds (`servo` with `{"artifact", "creature"}` is returned once as `"servo"`, and excluded when `uid == source_id`).

### Reproduced Weaknesses
1. **Unnormalized Casing Trap:** Passing raw Scryfall Title-Case types `{"servo": {"Artifact", "Creature"}}` returns `set()` (`[]`) because `candidates()` compares lowercase `self.kinds` directly without normalizing caller type strings.
2. **Choice Semantics Discarded in Graph Projection:** On *Deadly Dispute*, `extract_profile()` converts one `Sacrifice(kinds=("artifact", "creature"))` choice into five flat independent signals (`sacrifice_artifact`, `artifact_token`, `artifact`, `sacrifice_creature`, `creature_token`) plus `draw`, `treasure`, etc., and does **not** retain any structured `Sacrifice` record on `Profile`. Downstream consumers cannot tell that satisfying `sacrifice_artifact` and `sacrifice_creature` requires only one permanent—or that one card cannot pay both clauses separately as an engine loop.
3. **Silent Loss of `enchantment` & `land` in `signals.py`:** Although `parse_sacrifice()` explicitly parses `enchantment` (*Disturbing Mirth*) and `land` (*Renewal*), [`signals.py` lines 344–351](../../engine/app/card_intel/signals.py#L344-L351) only emit `sacrifice_creature` and `sacrifice_artifact`. Thus `Renewal` (`As an additional cost to cast this spell, sacrifice a land`) parses cleanly in `sacrifice.py` yet leaves zero land-sacrifice signal on `Profile`.
4. **Asymmetric `another` Scope:** `"Sacrifice an artifact or another creature: Draw a card."` returns `parse_sacrifice(...) == None` (`article` only precedes `<first>`) and falls back to `sacrifice_artifact` only.

---

## 4. Review of PR #30 (`mechanics_audit.py`, `equipment_probe.py`, `mechanics_labels.json`, `extract_profile`)

1. **`observe()` Keyword-Origin Bug ([`mechanics_audit.py`](../../engine/benchmarks/mechanics_audit.py#L51)):** Filtering `signals = [s for s in profile.signals if s.origin == "text"]` excludes intrinsic keyword providers added with `origin="keyword"`. Live check on a synthetic `Cycling {2}` spell produced `hits["draw"] = {'mention': True, 'provider': False, 'compiled': False}` even though `'draw'` was present in `channels`.
2. **`observe()` First-Evidence Collision:** `found.setdefault()` keeps `"Lifelink"` (`life_gain`) if `Lifelink` appears before `"When this creature enters, you gain 3 life."`. Even though the compiled effect triggers (`hits["life_gain"]["compiled"] == True`), `hits["life_gain"]["provider"]` becomes `False` because `"Lifelink"` is absent from the `"gain ... life"` line set.
3. **`CUES["sacrifice_creature"]` Cross-Clause False Matches:** `r"\bsacrifices? [^.;]{0,40}\bcreatures?\b"` matches across colons and commas (reproduced on *Blood Fountain* `"Sacrifice this artifact: Return up to two target creature cards..."` and *Piper Wright, Publick Reporter* `"Whenever you sacrifice a Clue, put a +1/+1 counter on target creature..."`), inflating mention counts with known false negatives.
4. **Split / Multi-Face Face-2 Drop ([`signals.py` line 215](../../engine/app/card_intel/signals.py#L215)):** `extract_profile()` only inspects `card_faces[1]` when `layout in {"modal_dfc", "transform"}`. Testing `Depose // Deploy` (`layout="split"`) dropped *Deploy* entirely from both `signals` and `back_face_signals`.
5. **Isolated `equipment_probe.py` Scope & Scryfall Reminder Brittleness:**
   - `parse_equipment()` returns `None` when Scryfall Oracle text includes reminder text (`Equip {1} ({1}: Attach to target creature you control. Equip only as a sorcery.)`), matching zero real Oracle strings unchanged.
   - `equip()` assumes a hard-coded `{cost}`, `+P/-T` debuff causing 0-toughness SBA vs single-use sacrifice outlet without modeling toughness multipliers, replacement triggers beyond boolean exile, or non-toughness death triggers.
6. **Independent Audit of All 60 PR #30 Sample Labels (`mechanics_labels.json`) & 31 Contrasts:**
   - **Class Imbalance:** `57 true` vs `3 false` (`counter`: 9:1, `creature_token`: 10:0, `draw`: 10:0, `graveyard_return`: 10:0, `life_gain`: 10:0, `sacrifice_creature`: 8:2). Cue-filtered sampling cannot measure false-positive rate or overall precision.
   - **The Wind Crystal Disagreement / Boundary Gap (`life_gain = true`):** `MECHANICS_AUDIT.md` states *"The Wind Crystal can grant lifelink. Its multiplier alone would not qualify"*, yet `mechanics_labels.json` labels `The Wind Crystal` as `true` based on its unquoted activated ability granting lifelink (`Creatures you control gain lifelink until end of turn`), while leaving quoted permanent-grant abilities elsewhere ambiguous. Clear rubric alignment is needed across replacement multipliers, unquoted keyword grants, and quoted ability grants.
   - **Graveyard Return Granularity (`graveyard_return`):** *Spit Flame* and *Sosuke's Summons* only recur *themselves* from the graveyard rather than acting as recursion/reanimation for other cards in the 99, yet share the exact same `true` label and `graveyard_return` channel as *Malevolent Awakening* and *Mirko, Obsessive Theorist*.
   - **Verified Correct Negatives (`3/3`):** *Michelangelo, Mutant BFF* (`counter = false` via Mutagen token), *Blood Fountain* (`sacrifice_creature = false` via Blood token), and *Piper Wright* (`sacrifice_creature = false` via Clue trigger) match the rubric cleanly.

---

## 5. Architectural Challenges & Concrete Recommendations Before R5 / Calibration

1. **Eliminate Silent Greedy Fallbacks After Structural Rejection (High Priority):**
   - **Challenge:** Letting `SUPPLY_RULES` run after `parse_sacrifice()` returns `None` makes every precision safeguard in `sacrifice.py` ineffective.
   - **Recommendation:** Route each clause into a single parser decision returning either a typed `ClauseEffect` / `ActionChoice` OR an explicit **abstention** reason (`unsupported_cost`, `opponent_actor_unclear`, `conditional_or`). Keep unknown/abstained clauses visible rather than guessing with loose regexes—this directly prepares clean inputs for the agreed **hybrid deterministic + offline NLP/ML** architecture, where ML can resolve parser abstentions rather than fighting regex false positives.
2. **Preserve Structured Action / Choice Graphs (`Profile` IR):**
   - Keep `Sacrifice` / typed cost choices as structured metadata on `Profile` (with normalized lowercase `kinds`, `actor`, `timing`, `optional`, `cardinality`, `restriction`, and raw `evidence`) so simulation, strategy clustering, and Explanation UI know whether an outlet is unconditional, opponent-dependent, mutually exclusive across types, or restricted (`with flying`, `Token`, `Land`).
3. **Broaden `OTHER` / Actor & Zone Parsing Before Rule Expansion:**
   - Separate sentence splitting cleanly around `:`, `.`, and `;`, parse who controls each clause (`you`, `that player`, `target/each opponent`, `each player`, `any player`, `defending player`, `its controller`), handle multi-face layouts (`split`, `adventure`, `aftermath`, `room`) explicitly, and strip reminder text *only* while tracking whether intrinsic keywords (`Cycling`, `Blitz`, `Eternalize`) directly act for the controller.
4. **Stratified Adversarial Validation Sets:**
   - Replace cue-only positive-heavy sampling (`57:3`) with balanced validation sets stratified across: (a) standard positives, (b) non-cue keyword/alternate wording misses, (c) adversarial negatives (opponent-only, replacement-only, restriction/tax, generated tokens), and (d) explicit abstention/ambiguous boundaries. Track `accuracy`, `missed cases` (FN), `false positives` (FP), and `abstentions` separately.
