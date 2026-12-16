# Independent Mechanics Engine Review (PRs #33, #35, and #36)

- **Baseline Commit (`main`):** `e3ea727` (Merge PR #36)
- **Modules Audited (Read-Only):**
  - [`engine/app/card_intel/mechanics.py`](../../engine/app/card_intel/mechanics.py) (PR #33, PR #36)
  - [`engine/app/card_intel/sacrifice.py`](../../engine/app/card_intel/sacrifice.py) (PR #31, PR #35)
  - [`engine/app/card_intel/signals.py`](../../engine/app/card_intel/signals.py) (PR #30, PR #31, PR #35)
  - [`engine/app/card_intel/attributes.py`](../../engine/app/card_intel/attributes.py) (PR #23)
  - [`engine/app/card_intel/strategy.py`](../../engine/app/card_intel/strategy.py), [`specificity.py`](../../engine/app/card_intel/specificity.py), [`knowledge.py`](../../engine/app/card_intel/knowledge.py)
  - [`engine/app/simulator/mechanics_lab.py`](../../engine/app/simulator/mechanics_lab.py) (PR #33, PR #36)
  - [`engine/benchmarks/mechanics_audit.py`](../../engine/benchmarks/mechanics_audit.py), [`equipment_probe.py`](../../engine/benchmarks/equipment_probe.py), [`mechanics_lab.py`](../../engine/benchmarks/mechanics_lab.py)
- **Exclusions & Governance:** PR #32 draw-study predictions (`DRAW_STUDY.md`, `draw_results.json`, `draw_methods.py`, `draw_study.py`, `draw_development.json`, `test_draw_study.py`) remain strictly unread to preserve Reviewer 2 blinding. Production code, simulator, analyzer, and scoring formulas were left untouched. All observed behavior below was verified live against `e3ea727` using real Scryfall Oracle JSON.

---

## Taxonomy Used in This Review

Every finding is tagged with one explicit root classification:

- **Implementation Bug:** Code does not implement its own documented contract or regex/logic malfunctions on intended inputs.
- **Rules Interpretation Error:** Logic violates Magic: The Gathering Comprehensive Rules (CR) for an accepted card or action.
- **Intentional Limitation:** Scope boundary explicitly documented by Codex in docstrings or `MECHANICS_LAB.md`.
- **Missing Mechanic:** Valid, common Commander mechanic not yet represented in the grammar/engine.
- **Unsafe Assumption:** Structural design choice that creates silent corruption, false positives, or architectural dead ends as coverage expands.
- **Performance Limitation:** Asymptotic or serialization bottleneck when scaling to full decks/catalogs.

---

## 1. Resolution Status of Prior Findings (`PR30_PR31_REVIEW.md`)

Re-executed all prior counterexamples against `main` (`e3ea727`) after PR #35:

| Prior Finding (`PR30_PR31_REVIEW.md`) | Status on `e3ea727` | Live Observed Verification |
| --- | --- | --- |
| Silent `SUPPLY_RULES` sacrifice fallback bypassing `parse_sacrifice` declines | **Resolved** | [`signals.py`](../../engine/app/card_intel/signals.py#L343-L355) removed sacrifice regex fallback; `"pay {4} or sacrifice"`, `"artifact and creature"`, `"with flying"`, `"two creatures"`, and *Braids, Arisen Nightmare* now emit `0` false sacrifice signals and record `unparsed_sacrifices`. |
| Opponent edicts (`Grave Pact`) and `"each_other"` missing trigger prefixes | **Resolved** | *Grave Pact* parses `Sacrifice(actor="each_other", timing="resolution", kinds=("creature",))` and emits `[]` controller `sacrifice_*` signals. |
| `Sacrifice.candidates()` case-sensitivity on Title-Case Scryfall types | **Resolved** | [`sacrifice.py#L39`](../../engine/app/card_intel/sacrifice.py#L39) normalizes `t.lower()` before membership check. |
| `Sacrifice` choice objects & rejected clauses discarded from `Profile` | **Resolved** | [`signals.py#L28-L29`](../../engine/app/card_intel/signals.py#L28-L29) & `frontend/src/types/api.ts` retain `sacrifice_choices` and `unparsed_sacrifices`. |
| `observe()` keyword-origin drop (`Cycling`) & `found.setdefault()` collision (`Lifelink`) | **Partially Resolved** | `mechanics_audit.py#L130` added `card_provider`, but `observe()` line 51 (`s.origin == "text"`) still marks `provider=False` on keyword providers & `setdefault` collisions. |
| 5 `OTHER` opponent bypasses (`unless they pay or...`, `defending player`, `its controller`, `enchanted creature's controller`, `pay {2} or sacrifice`) | **Partially Resolved** | Fixed on *sacrifice* (via `review_sacrifices` + fallback removal), **STILL OPEN** on `draw`, `counter`, `mill_event`, `discard`, `life_gain` whenever disjunctive `"or <action>"` follows `they pay {N}`. |
| `"each_player"`, `"target_player"`, and `"any_player"` (`Excavation`, *Innocent Blood*, *Gravelighter*, *Diabolic Edict*) projecting as controller outlets | **Still Open (Regressed in projection)** | [`sacrifice.py`](../../engine/app/card_intel/sacrifice.py#L62-L66) now parses them cleanly, **but [`signals.py#L347`](../../engine/app/card_intel/signals.py#L347) explicitly maps `any_player`, `each_player`, and `target_player` into `sacrifice_creature: provides` and `creature_token: uses`**! |
| `strategy.py` flattening `Sacrifice` choices into independent edges & missing `sacrifice_enchantment` / `sacrifice_land` | **Still Open** | `Deadly Dispute` still expands into independent `sacrifice_creature` + `sacrifice_artifact` + `creature_token` + `artifact_token` edges; `Renewal` (`sacrifice_land`) has no `FAMILY` entry or `uses` consumers. |
| Multi-face second-face drop for `split`, `adventure`, `aftermath`, `room` (`Depose // Deploy`) | **Still Open** | [`signals.py#L215`](../../engine/app/card_intel/signals.py#L215) still restricts to `{"modal_dfc", "transform"}`. *Deploy*, *Stomp*, *Memory* are dropped completely. |
| `CUES["sacrifice_creature"]` cross-clause noise (*Blood Fountain*, *Piper Wright*) | **Still Open** | [`mechanics_audit.py#L22`](../../engine/benchmarks/mechanics_audit.py#L22) unchanged. |
| `equipment_probe.py` reminder-text brittleness & unbalanced `57:3` audit sample | **Still Open** | Unchanged; duplicated in `mechanics.py#L143`. |

---

## 2. Deep Technical Investigation (15 Areas)

### 2.1 Mana Production and Spending Restrictions
- **Implementation Bug — `SPENDING` singular/plural & phrasing gaps ([`mechanics.py#L32-L43`](../../engine/app/card_intel/mechanics.py#L32-L43)):**
  - *Expected:* Classic restricted mana rocks/creatures (*Mishra's Workshop*, *Vedalken Engineer*, *Pillar of the Paruns*, *Delighted Halfling*) parse spending constraints or explicitly abstain with structured reason.
  - *Observed:* `"Spend this mana only to cast an artifact spell."` is matched, yet real Scryfall Oracle text on *Mishra's Workshop* (`"...cast artifact spells."`), *Vedalken Engineer* (`"...cast artifact spells or activate abilities of artifacts."`), and *Pillar of the Paruns* (`"...cast a multicolored spell."`) all fail lookup in `SPENDING` and fall into `face.unknown`.
- **Implementation Bug — Lowercase `board.identity` silently produces zero mana ([`mechanics_lab.py#L109-L114`](../../engine/app/simulator/mechanics_lab.py#L109-L114)):**
  - *Expected (CR 903.4 / validation contract):* Passing `"gu"` for Simic commander color identity either normalizes to `{"G", "U"}` or raises a configuration `ValueError`.
  - *Observed:* `enter(Board({}, identity="gu"), "sig", describe(Arcane Signet)[0])` → `activate(board, "sig", 0)` taps *Arcane Signet* (`events=('tap', 'add:')`), adds `""` (zero mana) without error because `"gu"` is never uppercased before intersecting `{"W","U","B","R","G"}`.
- **Implementation Bug — `attributes.ANY_COLOR` misses identity lands/rocks ([`attributes.py#L21-L24`](../../engine/app/card_intel/attributes.py#L21-L24)):**
  - *Expected:* Inspector `colors_produced` detects `["W","U","B","R","G"]` (or commander-identity colors) on *Command Tower* and *Arcane Signet*.
  - *Observed:* `ANY_COLOR` requires `(?=[.,]|$)`, so `"Add one mana of any color in your commander's color identity."` yields `colors_produced: []`.
- **Rules Interpretation Error / Missing Mechanic — `"this mana can't be spent to pay generic mana costs"` (*Jegantha*) & `"of any one color"` (*Gilded Lotus*):**
  - Negative restrictions (*Jegantha*, *Thran Turbine*) and multi-unit any-color production (*Gilded Lotus*, *Nyxbloom Ancient*) are unparsed (`unknown`). Because negative restrictions require prohibiting generic payments rather than whitelisting `spells`/`abilities`, extending `Spending` to support prohibitions cleanly is essential before broad mana simulation.
- **Intentional Limitation — Printed mana only; multi-color `"any combination"` & variable scaling (*Faeburrow Elder*, *Lotus Bloom*):** Documented in `MECHANICS_LAB.md`.

### 2.2 Generic vs Explicit Colorless Mana
- **Verified Correct Behavior (Positive Check):** `_pay()` ([`mechanics_lab.py#L70-L82`](../../engine/app/simulator/mechanics_lab.py#L70-L82)) enforces CR 106.1b / 107.4c cleanly for single-step costs: `{1}{C}` rejects `pool="GG"` (`ValueError: Missing required mana type`) and accepts `pool="CG"` leaving `""`.
- **Missing Mechanic / Rules Gap — Phyrexian (`{B/P}`), Hybrid (`{G/U}`), Snow (`{S}`), `{2/W}`, and `{X}` costs:** All raise `Unsupported mana cost` in `pay_printed_mana`, even though Commander decks routinely pay hybrid `{G/U}` with either color or Phyrexian pips with 2 life.
- **Rules Interpretation Error (Latent) — Cost ordering vs generic/color distinction in `MANA`:** Multi-digit generic costs `{10}` match `re.fullmatch`, and `COLORS + "C"` validates unit symbols cleanly; however `"C"` cannot be prevented from paying generic `{1}` except by `Spending` restrictions, which currently lack a `forbid_generic` flag (*Jegantha*).

### 2.3 Alternative Legal Mana Payment Orders
- **Rules Interpretation Error & Unsafe Assumption — Single-pass greedy order in `_pay()` fails BOTH ways ([`mechanics_lab.py#L58-L88`](../../engine/app/simulator/mechanics_lab.py#L58-L88)):**
  - *Expected (CR 118.3 / player agency):* If a valid assignment exists partitioning remaining pool units across two sequential legal plays, the player can choose it rather than artificially going bankrupt on play 2.
  - *Observed Failure 1 (Unrestricted Pool — FIFO Burn):*
    - Start `Board({}, pool="GU")` (generated from tapping *Simic Growth Chamber* or dual lands).
    - Cast *Sol Ring* (`{1}`): `_pay` consumes `eligible[0]` = `'G'`, leaving `pool='U'`.
    - Cast *Llanowar Elves* (`{G}`): **FAILS** with `ValueError: Missing required mana type` despite `GU` trivially paying `{1}` (`U`) + `{G}` (`G`)!
  - *Observed Failure 2 (Restricted-First Heuristic Backfires):*
    - `MECHANICS_LAB.md` claims preferring restricted units on generic ties helps preserve unrestricted mana. Counterexample: Start `Board({}, pool="CC", restricted=(("U", SpendCreatureOnly),))` (1 blue creature-only mana + 2 colorless unrestricted).
    - Step 1: Cast *Gingerbrute* (`{1}`, Artifact Creature). `_pay` places `U:creature` **first** in `eligible`, consumes `'U'` for `{1}`, leaving `pool="CC", restricted=()`.
    - Step 2: Cast *Delver of Secrets* (`{U}`, Creature). **FAILS** with `ValueError: Missing required mana type`, even though paying `{C}` for *Gingerbrute* and `{U}` for *Delver* leaves `{C}` floating!
  - **Architectural Critique:** Because a single mana window in Commander typically contains `<= 20` floating units, greedy fixed tie-breaking is unnecessary. Even keeping `_pay` local to one action, greedy consumption over a sequence produces false illegality bugs; an exact lookahead / solver across queued casts (or returning candidate payment plans in an optimizer) eliminates both failure modes completely.

### 2.4 Conditional Mana and Restricted Abilities
- **Missing Mechanic & Unsafe Assumption:**
  - `Metalcraft` (*Mox Opal*), `Delirium`, `"as long as you control your commander"`, `"Activate only once each turn"`, and `"Activate only as a sorcery"` outside Equip (e.g. *Birthing Pod*, *Sundial of the Infinite*) fail `mechanics.py`.
  - **Unsafe Assumption on Restriction Clauses:** `effect_of()` ([`mechanics.py#L92`](../../engine/app/card_intel/mechanics.py#L92)) splits strictly on `" Spend this mana only to "`. Real cards frequently combine restrictions in the same sentence with `"and that spell can't be countered"` (*Delighted Halfling*, *Cavern of Souls*), `"When you spend this mana..."` (*Hall of the Bandit Lord*), or `"Use this mana only..."` (older templating) or put activation restrictions after `"Draw a card."` (`"Activate only once each turn."`).
  - **Implementation Bug in `attributes.CONDITIONS` ([`attributes.py#L10-L18`](../../engine/app/card_intel/attributes.py#L10-L18)):** *Adarkar Wastes* (`"{T}: Add {W} or {U}. This land deals 1 damage to you."`) has **empty** `conditions: []` in inspector attributes, hiding pain-land life loss, while *Ancient Ziggurat* parses `colors_produced: ['W','U','B','R','G']` without warning downstream UI consumers that those 5 colors are unusable on noncreature spells unless they parse raw strings in `conditions`.

### 2.5 Summoning Sickness and Tap Restrictions
- **Implementation Bug — `attributes.py` `"Flash, haste"` false sickness warning ([`attributes.py#L32-L36, L62`](../../engine/app/card_intel/attributes.py#L32-L36)):**
  - *Expected:* A creature with `"Flash, haste\n{T}: Add {R}."` has `summoning_sick_relevant == False`.
  - *Observed:* Live test returned `{'colors_produced': ['R'], 'activation_speed': 'instant_speed', 'summoning_sick_relevant': True, 'conditions': []}` because `"flash"` is absent from `STATIC`, causing `STATIC.match("Flash, haste")` to return `None`! Similarly `"Menace, haste"` works only if `STATIC` starts cleanly, while `"Flying, ward {2}, haste"` fails whenever `ward {2}` is not in `STATIC`!
- **Rules Interpretation Error — `sick=False` on Non-Creature Permanents ([`mechanics_lab.py#L41-L45`](../../engine/app/simulator/mechanics_lab.py#L41-L45)):**
  - *Expected (CR 302.6):* Every permanent entering the battlefield has summoning sickness since entering this turn; CR 302.6 only *exempts* non-creatures while they aren't creatures. Once Vehicle crewing, *Ensoul Artifact*, or land animation is added to `mechanics_lab.py`, an *Artifact* or *Land* entered this turn that becomes a creature MUST still have `sick=True`!
- **Verified Positive:** Tapped-entry lands (*Enter tapped*), creature `{T}` sickness blocking, `next_turn` clearing both `tapped` and `sick`, and artifact immediate `{T}` with double-tap rejection all pass CR checks cleanly (`test_mechanics_lab.py` & live checks on *Mind Stone*).

### 2.6 Simultaneous and Alternative Sacrifice Costs
- **Resolved in PR #35 (Parser & Profile Safety):**
  - *Deadly Dispute* preserves one `Sacrifice(actor='controller', timing='cast', kinds=('artifact', 'creature'))` without duplication in `candidates()`.
  - Simultaneous `"Sacrifice an artifact and a creature"`, restricted `"with flying"`, multi-body `"two creatures"`, disjunctive `"pay {4} or sacrifice"`, and 5-way *Braids, Arisen Nightmare* cleanly abstain into `unparsed_sacrifices` (`0` fabricated outlets).
- **Implementation Bug — Asymmetric `another` scope & `"other than ..."`:**
  - `"Sacrifice an artifact or another creature: Draw a card."` still returns `None` -> `unparsed_sacrifices` because `article` precedes `<first>` only in `sacrifice.py#L44`.
- **Implementation Bug — Self-sacrifice misses `enchantment` in `mechanics.py#L123`:**
  - *Seal of Cleansing* (`"Sacrifice this enchantment: Destroy target artifact or enchantment."`) parses `{1}`? No, `"Sacrifice this enchantment"` is rejected by `mechanics.py#L123` (`(?:artifact|creature|permanent|land)`) AND rejected by `sacrifice.py#L44` (uses `"this"` not `"a/an"`), dropping all *Seal of ...* / *Omen of ...* enchantments!

### 2.7 Controller, Opponent, and Target Attribution
- **CRITICAL Rules Interpretation Error — Non-Controller Sacrifice Actors Emitting Controller Signals ([`signals.py#L347`](../../engine/app/card_intel/signals.py#L347)):**
  - *Expected:*
    - *Diabolic Edict* (`actor="target_player"`): opponent removal in 99.9% of Commander plays — it is **NOT** a reliable controller sacrifice outlet, and does **NOT** create `creature_token: uses` demand linking to *Avenger of Zendikar*!
    - *Excavation* (`actor="any_player"`): symmetric table outlet; labeling it identically to *Ashnod's Altar* hides symmetry risk.
    - *Innocent Blood* / *Gravelighter* (`actor="each_player"`): symmetrical edict, not a repeatable controller outlet.
  - *Observed:* Live test confirms *Diabolic Edict* emits `('sacrifice_creature', 'provides')` + `('creature_token', 'uses')`, creating `[Link(source='Avenger of Zendikar', target='Diabolic Edict', channel='creature_token')]`! Similarly *Excavation* emits `('sacrifice_land', 'provides')` identically to *Zuran Orb*.
- **Implementation Bug — `"Only your opponents may activate this ability."` Misattributed as Controller ([`sacrifice.py#L79-L80`](../../engine/app/card_intel/sacrifice.py#L79-L80)):**
  - *Expected:* An ability restricted to opponents must never classify as `actor="controller"`.
  - *Observed:* `parse_sacrifice("{T}, Sacrifice a creature: Draw a card. Only your opponents may activate this ability.")` returns `actor="controller"`, and `signals.py` emits `sacrifice_creature: provides`! (`mechanics.py#L126` also never checks `choice.actor == "controller"`, relying accidentally on `effect_of()` failing trailing sentences.)
- **Implementation Bug — `OTHER` Suppresses Opponent-Triggered Controller Payoffs AND Fails Disjunctive `"or"` clauses ([`signals.py#L197-L201, L357`](../../engine/app/card_intel/signals.py#L197-L201)):**
  - *False Negative Example:* *Consecrated Sphinx* (`"Whenever an opponent draws a card, you may draw two cards."`) drops `draw: provides` completely because `"an opponent draws"` triggers `OTHER`, aborting the whole sentence! Same for `"When this creature dies, each opponent draws two cards."` vs `"Whenever an opponent discards a card, you draw a card."` (*Waste Not* / *Geth's Grimoire* lose controller payoff whenever opponent action verb is in `OTHER`!).
  - *False Positive Bypass Example:* `"Target opponent loses 2 life unless they pay {2} or draw a card."` emits `draw: provides` because `OTHER` matched `they pay`, leaving `or draw a card` unguarded! Verified identically for `or put a +1/+1 counter`, `or mill four cards`, and `or discard a card`.
- **Implementation Bug — Self-Targetable & Symmetrical Draw Ignored:** *Ancestral Recall*, *Sign in Blood*, *Blue Sun's Zenith*, *Stroke of Genius* (`"Target player draws..."`), and *Howling Mine* / *Wheel of Fortune* (`"Each player ... draws..."`) all fail `SUPPLY["draw"]` (`draw` singular + `OTHER` rejection).

### 2.8 Equipment Attachment and Removal
- **Verified Positive (Real *Skullclamp* & Two-Equipment Interactions):**
  - Moving a `+0/+2` Equipment off a clamped 1/1 creature immediately recalculates net toughness `<= 0` and awards 2 draws via `last-known` attachment (`c1_alive=False, draws=2`). Stacking two *Skullclamp*s on a 2/2 creature triggers both `equipped_dies` abilities (`draws=4`). Legal sorcery-window and non-creature equip rejections pass cleanly.
- **Implementation Bug — Reminder Text & Variant Equip Costs Unparsed ([`mechanics.py#L143`](../../engine/app/card_intel/mechanics.py#L143)):**
  - *Expected:* Real Scryfall *Shuko* (`"Equip {0} ({0}: Attach to target creature you control. Equip only as a sorcery.)"`) and *Swiftfoot Boots* (`"Equip {1} ({1}: ...)"`) parse `Attach` just like *Skullclamp* (whose Scryfall printing happens to omit reminder text).
  - *Observed:* Both *Shuko* and *Swiftfoot Boots* fall into `unknown`, blocking any board containing them! *Lion Sash* (`Reconfigure {2}`), *Executioner's Hood* (`Intimidate` / keyword grants), and `"Equip Knight {1}"` are also unsupported.
- **Implementation Bug (Latent) — State Clobber in `activate()` ([`mechanics_lab.py#L158-L170`](../../engine/app/simulator/mechanics_lab.py#L158-L170)):**
  - Line 159 sets `objects[source] = replace(obj, tapped=True)` when `cost.tap=True`, and line 170 sets `objects[source] = replace(obj, attached_to=target)` using the **stale** `obj` instead of `objects[source]`. An ability that both taps and attaches would silently untap the permanent.
- **Rules Interpretation Gap — Unattach/Re-attach Costless Check & Aura Absence:** Re-equipping an already-attached Equipment to the *same* creature (`target == obj.attached_to`) spends mana and succeeds, which is CR-legal (and triggers *Valduk*/*equipment* events if added), while Auras and equipment-destruction detachment (`unattach when equipment leaves` vs `creature leaves`) are unmodeled beyond `leave(uid)` clearing `attached_to`.

### 2.9 Zero Toughness and State-Based Actions
- **Intentional Limitation / Missing Mechanic — Fixed-Toughness Precondition & Cascade SBAs:**
  - `mechanics_lab.py` passes CR 704.5f for negative-toughness equipment on static-toughness creatures (`Skullclamp`), cleanly distinguishing zero-toughness SBAs from sacrifice (`'sacrifice' not in events`).
  - **Gaps:**
    1. `0/0` creatures that enter with `+1/+1` counters (*Walking Ballista*, *Hangarback Walker*, Hydra tokens) cannot `enter()` (`toughness <= 0` raises `ValueError`).
    2. Global anthem / layer-7c dependency chains (e.g., an attached equipment whose static ability grants `+1/+1` to *other* creatures or scales `"for each artifact you control"` like *Cranial Plating*) cannot affect SBA recalculation, and `for uid, permanent in list(objects.items())` iterates once without multi-pass SBA stabilization (if creature A dying removes a static buff sustaining creature B, B does not die in the same SBA check!).
    3. Marked damage (`lethal damage SBA`, CR 704.5g) is unmodeled.

### 2.10 Death Triggers and Exile Replacements
- **Unsafe Assumption / Rules Interpretation Error — Single Global Boolean `board.exile_instead` ([`mechanics_lab.py#L30, L179-L180`](../../engine/app/simulator/mechanics_lab.py#L30)):**
  - *Expected:* Under CR 614, replacement effects are card/controller/token/zone-scoped:
    - *Leyline of the Void*: exiles only **opponents'** cards.
    - *Kalitas, Traitor of Ghet*: exiles only **nontoken** creatures **opponents** control.
    - *Unearth* / *Decayed*: exiles **that specific permanent**.
    - *Rest in Peace*: exiles controller's cards AND tokens (wait: under CR 111.6 / Rest in Peace, tokens aren't cards yet `"If a card or token would be put into a graveyard..."` exiles both).
    - *Blightsteel Colossus*: shuffles instead (`"dies"` never fires, `"graveyard"` never reached, `"exile"` never reached).
  - *Observed:* Toggling `exile_instead=True` applies blindly to **all** permanents, marking *Mind Stone* (`('tap', 'sacrifice', 'exile', 'draw')`) identically whether *Rest in Peace* or *Leyline* was meant, and cannot represent non-exile replacements (*Blightsteel*, *Darksteel Colossus*, *Progenitus*).
- **Missing Mechanic — Creature-Controller Death Triggers (*Blood Artist*, *Zulaport Cutthroat*, *Pitiless Plunderer*, *Dictate of Erebos*):** Only `Whenever equipped creature dies, draw ...` on an Equipment is executed; `Blood Artist` and all permanent-level death listeners stay in `unknown` and block board execution.

### 2.11 Multiple Abilities on a Single Permanent
- **Implementation Bug — `mechanics_lab.py:38` Equates Any `"entry"` Ability with Enters-Tapped:**
  - `tapped=any(a.kind == "entry" for a in face.abilities)` assumes every `entry` ability means `EntersTapped()`. Adding any other ETB (e.g., Shockland optional life payment or `"When ~ enters, draw a card."`) would silently force the permanent to enter tapped!
- **Positive Verified Behavior:** Multi-ability permanents with supported lines (*Mind Stone*, *Commander's Sphere*, *Phyrexian Tower*, *Skullclamp*) cleanly parse multiple abilities in index order (`0..N-1`), share tap state correctly (tapping *Mind Stone* for `{C}` blocks ability index `1`), and reject non-activated indices (`equipped_dies` / `continuous`).
- **Missing Mechanic / Bottleneck:** *Partial activation* is impossible — on any card with one supported ability and one unsupported line (1,704 Commander-legal faces in `mechanics_lab.json`, including *Birds of Paradise* (`Flying`), *Adarkar Wastes* (`deals 1 damage`), *Delighted Halfling* (`{T}: Add {C}` + restricted `{T}`), *Cavern of Souls*), `face.unknown` blocks **every** ability on the entire board!

### 2.12 Unsupported Oracle Clauses and Silent Fallbacks
- **CRITICAL Unsafe Assumption — Dual Personality Across Modules:**
  1. **`mechanics.py` / `mechanics_lab.py` (Too Strict — Board-Wide Lockout):** Because `mechanics_lab.py#L130` aborts on `any(p.face.unknown for p in objects.values())`, only **357 / 33,500 faces (`1.07%`)** and **325 / 1,422 mana faces (`22.9%`)** can ever participate on a board, and **1,097 mana faces** (plus virtually every creature with `Flying`, `Vigilance`, `Lifelink`, or a land with reminder text like basic `Forest`) fail board-wide!
  2. **`signals.py` (Too Permissive — Replacement Effects & Keyword Mentions Leak into `provides`):**
     - [`signals.py#L357`](../../engine/app/card_intel/signals.py#L357) checks `"instead of"`, NOT `"instead"`, so replacement doublers emit controller `provides` signals:
       - *Alhammarret's Archive*, *Teferi's Ageless Insight*, *Thought Reflection* → **all falsely emit `draw: provides`**!
       - *Angel of Vitality*, *Boon Reflection*, *Rhox Faithmender* → **falsely emit `life_gain: provides`**!
     - `SUPPLY["life_gain"]` matches bare `\blifelink\b`, so keyword-soup cards that only inspect graveyards/creatures for lifelink (**Cairn Wanderer**, **Majestic Myriarch**, **Soulflayer**) **falsely emit `life_gain: provides`**!
     - `pay_printed_mana()` ([`mechanics_lab.py#L95-L100`](../../engine/app/simulator/mechanics_lab.py#L95-L100)) skips the `face.unknown` check entirely — allowing simulated mana payment for *Deadly Dispute* (ignoring its mandatory sacrifice additional cost) or spells under *Thalia, Guardian of Thraben* on board without warning!

### 2.13 Multi-Face Cards and Separate Face Interpretation
- **Implementation Bug — `signals.py#L215` Drops Face 2 on `split`, `adventure`, `aftermath`, `room` (`Depose // Deploy`, *Bonecrusher Giant*, *Virtue of Persistence*, *Commit // Memory*, *Fire // Ice*):**
  - *Expected:* All non-Meld multi-face cards resolve signals from both faces cleanly and preserve face attribution so *Deploy* tokens/lifegain, *Stomp* damage, and *Memory* wheel/shuffle are visible.
  - *Observed:* Live test on `Depose // Deploy`, `Bonecrusher Giant`, `Virtue of Persistence`, `Commit // Memory`, `Fire // Ice` confirms `back_face_signals == []` and every second-face ability is completely lost!
- **Missing Integration — `strategy.py` Never Reads `back_face_signals`:**
  - Even on supported `modal_dfc` / `transform` cards (*Bala Ged Recovery*, *Valki, God of Lies*), [`strategy.py`](../../engine/app/card_intel/strategy.py#L92-L99) only iterates `p.signals`. And `extract_profile()` only forwards `back.signals` + `back.colors_produced`, silently discarding `back.sacrifice_choices`, `back.unparsed_sacrifices`, `back.activation_speed`, and `back.conditions`!
- **Rules Limitation in `mechanics.py`:** `describe(card)` handles `card_faces` cleanly per-face (`Delver`, `Bala Ged`), **except** `layout="split"` / `adventure` without separate `mana_cost` checks or Fuse/Cast-choice representation remain caller-managed, and `mechanics_lab.py#L98` rejects double-faced cards whose front face is a Land (*Modal DFC* back spell faces like *Kazandu Mammoth* vs *Sea Gate Restoration* depend on caller passing `faces[idx]`).

### 2.14 Impossible or Misleading Synergy Links (`strategy.py`)
Live graph verification produced concrete impossible/misleading links:

1. **Cast-Only Payoffs Linked to Artifact/Historic Lands (*Seat of the Synod* → *Jhoira, Weatherlight Captain* / *Sai, Master Thopterist*):**
   - *Expected:* You **play** lands; you never **cast** them (CR 305.1). Neither *Jhoira* (*"Whenever you cast a historic spell"*) nor *Sai* (*"Whenever you cast an artifact spell"*) triggers from *Seat of the Synod* or *Urza's Saga*.
   - *Observed:* Live `graph()` outputs `[Link(source='Seat of the Synod', target='Jhoira, Weatherlight Captain', channel='historic')]` and `[Link(source='Seat of the Synod', target='Sai, Master Thopterist', channel='artifact')]`! Root cause: `signals.py:269` puts `artifact` on lands while `DEMAND["artifact"]` triggers on `"whenever you cast an artifact spell"` without distinguishing `card_permanents_in_play` vs `cast_spell`!
2. **Self-Cycling Mistaken for External Cycling Payoff (*Lonely Sandbar* → *Shark Typhoon* in `jace_polymorph`):**
   - *Observed:* Real sample deck `jace_polymorph` emits `Link('Lonely Sandbar', 'Shark Typhoon', 'cycling')` because `DEMAND["cycling"]` includes `r"\byou cycle\b"`, matching *Shark Typhoon*'s own `"When you cycle Shark Typhoon..."` trigger! Cycling *Lonely Sandbar* never triggers *Shark Typhoon*.
3. **Catastrophic Negative ETBs Marked as Blink Payoffs (*Ephemerate* / *Conjurer's Closet* → *Leveler*):**
   - *Observed:* Live `graph()` outputs `Link('Ephemerate', 'Leveler', 'blink')` because `signals.py:325-333` treats **any** creature ETB as `blink: uses`, regardless of whether it exiles your own library (*Leveler*) or returns to hand.
4. **Inverted Downsides Mistaken for Synergies (`cedh_blue_farm` sample deck):**
   - *Observed:* In the top-tier 100-card *Blue Farm* sample, `strategy.graph()` found **3 total links in the entire deck**, and **all 3** link discard costs (`Gamble`, `Lion's Eye Diamond`, `Mox Diamond`) to **`Necropotence`** on channel `discard` — mistaking *Necropotence*'s downside (*"Whenever you discard a card, exile that card from your graveyard"*) for a discard payoff!
5. **Opponent Removal Linked as Token Sac Outlet (*Avenger of Zendikar* → *Diabolic Edict*):**
   - *Observed:* `Link('Avenger of Zendikar', 'Diabolic Edict', 'creature_token')` due to `target_player` sacrifice projecting into `creature_token: uses`.
6. **Replacement Multipliers & Keyword Mentions Linked as Direct Engines:**
   - *Observed:* `Alhammarret's Archive → Niv-Mizzet, Parun` (`draw`) and `Cairn Wanderer → Vito, Thorn of the Dusk Rose` (`life_gain`). Neither *Archive* draws cards by itself nor *Cairn Wanderer* actually has lifelink on an empty graveyard!
7. **Zero Anti-Synergy Detection in `card_intel`:** Pairs like *Rest in Peace* + *Blood Artist* / *Underworld Breach*, *Solemnity* + *Hardened Scales*, *Torpor Orb* + *Mulldrifter*, *Collector Ouphe* + *Sol Ring*, and *Spirit of the Labyrinth* + *Rhystic Study* produce `[]` conflict markers.

### 2.15 Missed Valid Card Interactions
1. **cEDH Near-Total Blind Spot (`3/100` links in `cedh_blue_farm`):** Core cEDH engines (*Underworld Breach* + *Lion's Eye Diamond* + *Brain Freeze*, *Thassa's Oracle* + *Demonic Consultation*, *Smothering Tithe* + *Wheel of Fortune*, *Tymna* + evasion creatures, *Kraum* + *Rhystic Study* / *Mystic Remora*) yield zero `strategy.py` links outside *Necropotence*'s false downside!
2. **Classic Token-Clamp & Token-Outlet Blind Spots (*Bitterblossom* + *Skullclamp*):** Both *Bitterblossom* (1/1 creature tokens) and *Skullclamp* (`+1/-1`, draw 2 on equipped dies) produce `links=[]` in `graph()`!
3. **Subtyped Land Ramp & Fetchlands Invisible to Landfall (*Nature's Lore*, *Three Visits*, *Farseek*, *Skyshroud Claim* + *Scute Swarm*):** `SIGNALS` requires literal `"land card"` (`signals.py:336`) and `"put ... land ... onto the battlefield"` (`signals.py:50`), missing `"Forest card"`, `"Plains, Island, Swamp, or Mountain card"`.
4. **Reanimation Spells Missing Standard Wording (*Reanimate*, *Animate Dead*, *Necromancy*, *Living Death*):** `"put target creature card from a graveyard onto the battlefield under your control"` misses `SUPPLY["graveyard_return"]` (`"return ... from your graveyard"`), breaking links to *Syr Konrad* and self-mill engines.
5. **Keyword Actions Hidden Inside Reminder Text (*Investigate* / *Thraben Inspector*, *Proliferate* / *Atraxa*, *Connive* / *Ledger Shredder*):** Because `signals.py:282` strips parenthetical reminder text blindly before checking `SUPPLY`, *Thraben Inspector* (Clue = artifact token!) emits **zero** artifact/token signals (`uses=['blink']` only!), missing *Academy Manufactor* and *Urza*; *Atraxa* emits zero `counter` signals!
6. **Opponent-Triggered Controller Engines Suppressed by `OTHER` (*Consecrated Sphinx*, *Faerie Mastermind*, *Waste Not*):** Any sentence containing an opponent action verb in `OTHER` (`draws`, `discards`, `mills`, `sacrifices`, `gains`) drops the controller reward clause following the comma.
7. **Triggered Symmetrical / Self-Target Draw & Damage-Drain Links:** *Sign in Blood* → *Sheoldred, the Apocalypse*, *Dark Depths* + *Thespian's Stage* (`Thespian's Stage` has `0` signals), *Isochron Scepter* + *Dramatic Reversal*, *Bolas's Citadel* + *Sensei's Divining Top*, *Mind Over Matter*, *Seal of Cleansing* all lack links.

---

## 3. Performance Observations (`e3ea727` Micro-Benchmarks)

Measured directly on 100 real cards on the dev VM (`Python 3.12`):

| Operation | Measured Time (100 Cards) | Scaling / Complexity Diagnosis (`Performance Limitation`) |
| --- | --- | --- |
| `profile(card)` warm (`knowledge.lookup` LRU hit) | **33.09 ms** (~0.33 ms/card) | Dominated by `canonical(card)` `json.dumps` + SHA-256 + `Profile.model_validate_json(stored)` **re-parsing JSON on every hit** ([`signals.py#L207`](../../engine/app/card_intel/signals.py#L207))! Returning an immutable deepcopy/model copy instead of JSON deserialization per hit can cut warm cost ~5–10×. |
| `profile(card)` cold (cache miss) | **61.25 ms** (~0.61 ms/card) | 38,000+ cards during offline batching ≈ ~23 s pure Python; `DEMAND_RULES` + `TRIBE_PATTERN` + `TRIBAL_CONTEXT` + `SUPPLY_RULES` run ~70 regex passes per Oracle line. |
| `strategy.graph(profiles, limit=None)` | **2.08 ms** (54 links) | Clean set-intersection by channel, **O(Σ |S_c|·|D_c|)** — can balloon cleanly on mono-tribe or artifact decks (`487` links on `precon_simic`, >2,000 on dense artifact lists); currently re-computed from scratch on every paginated `POST /api/v1/intelligence/links` call! |
| `mechanics.describe(card)` | **1.63 ms** (~16 µs/card) | Very fast linear line matching; safe to keep deterministic once partial parsing is separated cleanly. |

---

## 4. Critical Architectural Critique & Recommended Path Forward

1. **Board-Wide `face.unknown` Lockout Will Stall Rules Coverage Around ~1–3% (`mechanics_lab.py`):**
   - *Flaw:* Rejecting an entire board because any permanent has a single unparsed line (e.g., `Flying`, reminder text `({T}: Add {G}.)`, or a secondary combat ability) freezes **98.9%** of Commander-legal faces out of simulation (`357 / 33,500` in `mechanics_lab.json`). Worse, `pay_printed_mana()` silently bypasses this invariant (`mechanics_lab.py:95`), giving inconsistent safety guarantees.
   - *Better Alternative:* Classify unparsed lines by **scope of causal interference**:
     - `benign_for_action_lab` (combat keywords like `Flying`, `Vigilance`, `Menace`, `First strike`, flavor/reminder text) → tag on `Face` without blocking mana/equip/sacrifice tests;
     - `self_ability_unknown` (unparsed extra activated/triggered ability on permanent *A*) → blocks *that ability*, not unrelated mana/sacrifice actions on permanent *B*;
     - `global_rule_modifier` (`instead`, `can't`, `costs {1} more`, `enters tapped`, `additional cost`) → **explicitly blocks affected global actions** (including `pay_printed_mana`!).
2. **Flat String `provides`/`uses` Channels Structurally Confuse Synergy, Cost, Downside, and Anti-Synergy (`strategy.py`):**
   - *Flaw:* Reducing card text to `(channel, "provides" | "uses")` throws away **actor**, **zone**, **cast-vs-ETB**, **direct action vs replacement/prohibition**, and **polarity**. That single structural flaw explains *all* of *Necropotence* (`discard` downside), *Seat of the Synod* (`artifact` land → cast payoff), *Leveler* (`blink` suicide), *Archive* (`draw` replacement), and *Diabolic Edict* (`sacrifice_creature` edict).
   - *Better Alternative:* Replace raw channel pairs (or layer above them) with a compact **Typed Effect & Constraint IR**:
     - `EffectAtom(actor, trigger_or_timing, zone_from, zone_to, effect_kind in {direct, cost, replacement, prohibition, modifier}, object_filter, condition, polarity)`
     - Match links ONLY when constraints unify cleanly (`cast_spell` never unifies with `land` unless castable via alternate rules; `replacement` links as *multiplier* of `direct`, never as `direct`; `prohibition` generates `conflicts_with` edges!).
3. **Fixed Greedy Mana Order in `_pay()` Fails Multi-Action Sequencing (`mechanics_lab.py`):**
   - *Flaw:* Fixed `"restricted first"` fails *Gingerbrute* (`{1}`) → *Delver* (`{U}`), while FIFO unrestricted fails *Sol Ring* (`{1}`) → *Llanowar Elves* (`{G}`).
   - *Better Alternative:* Inside a single mana window, model remaining actions as a tiny **exact constraint / bipartite flow check** (pool size `<= 20` takes microseconds) that verifies whether a valid assignment exists, reserving flexible mana last (e.g., single-action heuristic: spend colorless before colored, spend most-constrained before least-constrained *for that action*, or backtrack across multi-step plans).
4. **Hybrid Architecture Prerequisite — Strict Abstention Discipline Before ML Comparison:**
   - Removing the `sacrifice` fallback in PR #35 proved that deterministic abstention works. Keeping silent regex fallbacks on `draw`, `life_gain`, `counter`, `mill_event`, and `OTHER` makes any downstream ML comparison noisy. Furthermore, a single binary draw question (`PR #32`) tests only **Level A** on one channel — architectural selection for MTGRanking requires measuring Levels **A through E** across our 15-category benchmark (`MECHANICS_VALIDATION_PLAN.md`).
