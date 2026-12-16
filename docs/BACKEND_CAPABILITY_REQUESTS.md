# Backend Capability Requests for Codex (`engine/`)

This specification defines concrete, prioritized backend extensions needed for the frontend to surface deeper statistical accuracy, untruncated mechanical evidence, richer V3+ card profiles, and experimental simulation modes without duplicating analytical logic client-side.

Every request below preserves backward compatibility with the current `POST /api/v1/analyze` contract (`engine/app/api/analyze.py` and `frontend/src/types/api.ts`).

---

## Priority Overview

| ID | Priority | Status on `main` | Capability | Existing Backend Foundation | Frontend Consumer |
|---|---|---|---|---|---|
| **R1** | **P0** | Implemented & Live-Verified | `EventCurve` Fixed-Horizon Rates, `waiting_turns`, & 95% Wilson CIs | `engine/app/simulator/events.py`, `api/analyze.py` | `SimulationExplorer.tsx`, `DeckComparisonView.tsx` |
| **R2** | **P0** | Implemented & Live-Verified | Explicit `combos_status` Enum + `engine_version` & `formula_version` on `/analyze` | `engine/app/api/analyze.py`, `health.py` | `DeckHistoryView.tsx`, `DeckComparisonView.tsx`, `AnalysisExplainabilityPanel.tsx` |
| **R3** | **P1** | Implemented & Live-Verified | Card-Scoped / Paginated Synergy Link Query (`POST /api/v1/intelligence/links`) | `engine/app/api/intelligence.py`, `card_intel/strategy.py` | `SynergyExplorer.tsx` (Live Pagination, Filters & 2-Hop Chains) |
| **R4** | **P1** | Implemented & Live-Verified | Card Intelligence V3+ Enriched Card Attributes & Sacrifice Choices | `engine/app/card_intel/signals.py`, `sacrifice.py`, `attributes.py` | `CardInspectorDrawer.tsx` |
| **R5** | **P2** | **Deferred** (Gated on [`CODEX_NEXT_ACTIONS.md`](./validation/CODEX_NEXT_ACTIONS.md) & [`validation/`](../engine/benchmarks/validation/README.md)) | Opt-In `SequencedSimulator` Stress-Test & 4-Seat Multiplayer Diagnostic Endpoints | `engine/app/simulator/sequenced.py`, `table.py` | `SimulationExplorer.tsx` (`FUTURE_SIMULATION_SCENARIOS` slots) |

---

## R1 (P0) — Export `EventCurve` Horizon Checkpoints & 95% Wilson Confidence Intervals

### Motivation
`engine/app/simulator/events.py` already calculates fixed-horizon hit rates (`by(turn)`), exact 95% Wilson score intervals (`interval(turn)`), restricted waiting turns (`waiting_turns`), and `median`, yet `POST /api/v1/analyze` only exposes window-end reach (`commander_cast_rate`) and conditional means (`avg_commander_cast_turn`). Today, `DeckComparisonView.tsx` must warn users that sampling noise cannot be quantified because CIs are missing.

### Proposed Schema Extension (`AnalyzeSimulationPayload`)
Add optional fields (defaulting cleanly to `None` when a simulator returns no curve or when static-only):

```python
class EventTurnMetric(BaseModel):
    turn: int = Field(..., ge=1)
    rate: float = Field(..., ge=0.0, le=1.0)
    ci_low: float = Field(..., ge=0.0, le=1.0)
    ci_high: float = Field(..., ge=0.0, le=1.0)

class EventCurveSummary(BaseModel):
    horizon: int = Field(..., ge=1)
    waiting_turns: float
    median_turn: int | None = None
    checkpoints: list[EventTurnMetric] = Field(default_factory=list)  # e.g. T2..T8

class AnalyzeSimulationPayload(SimulationReportPayload):
    # ... existing fields preserved untouched ...
    commander_event: EventCurveSummary | None = None
    payoff_event: EventCurveSummary | None = None
```

### Guardrails & Frontend Consumption
- `payoff_event` must remain `None` whenever no modeled nonland payoff card exists in the deck (matching `lens_payoff_rate = None` semantics).
- `ci_low` / `ci_high` represent Monte Carlo sampling uncertainty only, never opponent variance; the frontend will label them accordingly and highlight statistically non-overlapping deltas in `DeckComparisonView`.

---

## R2 (P0) — Explicit `combos_status` & Engine/Formula Provenance on `DeckAnalyzeResponse`

### Motivation
1. When Spellbook fails or is skipped, `DeckAnalyzeResponse.combos` is still populated with a zeroed `ComboLookupResponse` alongside a free-text `combo_warning`. Consumers need a machine-readable status enum.
2. `DeckHistoryView` and `DeckComparisonView` track `engineVersion` to separate calibration changes from deck edits, but `/analyze` currently omits `engine_version` and `formula_version` (forcing clients to join against `/api/health`).

### Proposed Schema Extension (`DeckAnalyzeResponse`)

```python
class DeckAnalyzeResponse(BaseModel):
    # ... existing fields preserved untouched ...
    engine_version: str | None = None
    formula_version: str | None = None
    combos_status: Literal["ok", "cached", "unavailable", "skipped"] = "ok"
```

### Backward Compatibility
- Existing clients reading `combo_warning` and `combos` continue working without change.
- `formula_version` only needs to bump when pillar weights, `combo_quality.py`, or `scoring.py` coefficients change.

---

## R3 (P1) — Card-Scoped / Untruncated Synergy Link Query & Strategy Truncation Counts

### Motivation
`inspect_deck()` caps `DeckAnalyzeResponse.intelligence.links` globally at `120` edges (prioritizing commander-adjacent edges). When dense decks exceed 120 links (`total_links > 120`), clicking a non-commander card in `SynergyExplorer`'s Ego-Graph can miss genuine incoming/outgoing links that were truncated on the wire.

### Proposed Endpoint (`POST /api/v1/intelligence/links`)
Keep `/analyze` compact (`links` capped at 120), and add an optional stateless query endpoint over resolved card names/text:

```python
class IntelligenceLinkQueryRequest(BaseModel):
    commanders: list[str]
    mainboard: list[str]
    card_name: str | None = None          # Filter links where source or target == card_name
    archetype: str | None = None          # Optional strategy family filter
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=200, ge=1, le=500)

class IntelligenceLinkQueryResponse(BaseModel):
    total_matching_links: int
    links: list[IntelligenceLink]
    two_hop_chains: list[list[str]] = Field(default_factory=list)  # Optional A -> B -> C provenance
```

Additionally, adding `truncated_link_count: int = 0` or `untruncated_edge_count` inside `intelligence.strategies[]` lets `StrategyIntelligenceCard` distinguish exact theme size from preview counts.

---

## R4 (P1) — Card Intelligence V3+ Rich Profile Attributes

### Motivation
[`CardInspectorDrawer`](../frontend/src/components/CardInspectorDrawer.tsx) and [`cardInspector.ts`](../frontend/src/lib/cardInspector.ts) already reserve `futureV3Metadata?: Record<string, unknown> | null` to accommodate richer per-card mechanical knowledge without breaking component contracts.

### Requested Profile Fields (`DeckIntelligence.profiles[]` extension)
Optional attributes per card profile when available:
- `colors_produced: list[str]` (mana colors/types the card can add)
- `activation_speed: Literal["instant_speed", "sorcery_speed", "triggered", "static", "mixed"] | null`
- `summoning_sick_relevant: bool | None`
- `back_face_signals: list[Signal]` (for MDFCs and transforming DFCs)
- `conditions: list[str]` (explicit restriction notes such as `"once per turn"`, `"during combat"`, `"non-Aura"`)

---

## R5 (P2) — Opt-In Sequenced Stress-Test & Multiplayer Diagnostic Endpoints

### Motivation
[`SimulationExplorer`](../frontend/src/components/SimulationExplorer.tsx) defines 6 typed `FUTURE_SIMULATION_SCENARIOS` slots (`interaction_removal`, `boardwipe_recovery`, `commander_removal`, `combat_development`, `combo_assembly`, `multiplayer_pods`) currently locked to `status: "planned"` with zero synthetic data. `V2.md` documents experimental `SequencedSimulator` (`Stress(remove=(4, 6), wipes=(5, 8))`) and 4-seat `table.py` runners offline, strictly gated from `power_rating`.

### Proposed Opt-In Endpoint (`POST /api/v1/simulate/stress`)
Keep `/analyze` fast with vectorized `GoldfishSimulator`, and expose stress/sequenced diagnostics on a separate opt-in endpoint (strictly labeled **Diagnostic Only — Does Not Affect Power Rating**):

```python
class StressSimulateRequest(BaseModel):
    decklist_text: str | None = None
    sample_deck_id: str | None = None
    iterations: int = Field(default=256, ge=32, le=2000)
    seed: int = 61703
    scenarios: list[Literal[
        "interaction_removal",
        "boardwipe_recovery",
        "commander_removal",
    ]] = ["boardwipe_recovery", "commander_removal"]

class ScenarioSimulationResult(BaseModel):
    scenario_id: str
    iterations: int
    commander_cast_rate: float | None = None
    commander_recast_rate: float | None = None
    post_wipe_mana_t6: float | None = None
    protection_saves: int = 0
    limitations: list[str] = Field(default_factory=list)
```

### Calibration Prerequisite
Per `V2.md` and `AGENTS.md`, `multiplayer_pods` and `combo_assembly` remain deferred until calibrated against held-out recorded Commander match logs with real stack/combat/combo resolution semantics.
