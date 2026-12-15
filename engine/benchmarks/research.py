"""Reproduce the Track B sensitivity study from offline lists and fixed assumptions."""

import argparse
import json
from dataclasses import replace
from math import sqrt

import numpy as np

from app.analyzer import SimulationMetricsInput, analyze_deck
from app.api.samples import get_sample_card_catalog
from app.combos.spellbook import ComboEntry, ComboLookupResponse, ComboPiece
from app.importers.resolver import CardResolver
from app.importers.text_parser import parse_decklist_text
from app.importers.validator import validate_commander_deck
from app.lenses import evaluate_deck_with_lenses
from app.simulator import Config, GoldfishSimulator, from_resolved
from benchmarks.calibrate import ROOT

# Snapshot from analyzer/scoring.py at be95e62. Audit only, never production logic.
POWER_WEIGHTS = dict(
    card_quality=0.18,
    synergy=0.14,
    wincons_combos=0.22,
    effective_speed=0.20,
    interaction_resilience=0.14,
    mana_base_consistency=0.12,
)

ORACLE = ("Thassa's Oracle", "Demonic Consultation")


def load(name):
    text = (ROOT / "decks" / (name + ".txt")).read_text(encoding="utf-8")
    return resolve(text)


def resolve(text):
    cards = CardResolver(get_sample_card_catalog()).resolve_deck(parse_decklist_text(text))
    commanders, main, _, issues = cards
    legality = validate_commander_deck(commanders, main, issues)
    if not legality.is_legal:
        raise ValueError(legality.errors)
    deck = from_resolved(commanders, main, evaluate_deck_with_lenses(commanders, main))
    return commanders, main, deck


def known_line(outcome="Win the game"):
    # One controlled input, deliberately not a full Spellbook response.
    line = ComboEntry(
        id="742-1295",
        piece_count=2,
        pieces=[ComboPiece(name=n) for n in ORACLE],
        mana_needed="{U}{U}{B}",
        produces=[outcome],
    )
    return ComboLookupResponse(
        deck_hash="single-line-study", total_exact_combos=1, two_card_combos=[line]
    )


def score(entries, report=None, combos=None):
    cmd, main, _ = entries
    metrics = SimulationMetricsInput(**report.metrics()) if report else None
    analysis = analyze_deck(cmd, main, simulation_metrics=metrics, combos=combos)
    raw = sum(POWER_WEIGHTS[p.key] * p.score for p in analysis.pillars)
    mismatches = {
        p.key: [p.weight, POWER_WEIGHTS[p.key]]
        for p in analysis.pillars
        if p.weight != POWER_WEIGHTS[p.key]
    }
    return dict(
        power=analysis.power_rating,
        weighted_only=round(raw, 2),
        residual=round(analysis.power_rating - raw, 2),
        displayed_vs_formula=mismatches,
        building=analysis.deckbuilding_score,
        pillars={p.key: p.score for p in analysis.pillars},
    )


def delta(values):
    mean = float(values.mean())
    margin = 1.96 * float(values.std(ddof=1)) / sqrt(len(values))
    return dict(mean=mean, approx95=[mean - margin, mean + margin])


def paired(before, after, config):
    """Match unchanged card positions before pairing shuffles. Retain redraw effects."""
    if before.commanders != after.commanders:
        raise ValueError("Compare only like command zones")
    remaining = list(after.library)
    aligned = []
    for card in before.library:
        if card in remaining:
            remaining.remove(card)
            aligned.append(card)
        else:
            aligned.append(None)
    extra = iter(remaining)
    after = replace(after, library=tuple(c or next(extra) for c in aligned))
    rngs = [np.random.default_rng(config.seed) for _ in range(2)]
    parts = []
    for start in range(0, config.iterations, 4096):
        size = min(4096, config.iterations - start)

        def sample(deck, rng, size=size):
            mana, _, lands, cmd, hit = GoldfishSimulator._batch(deck, config.turns, size, rng)
            return np.array([mana[2], lands < 3, (cmd > 0) & (cmd <= 4), hit > 0], dtype=float)

        parts.append(sample(after, rngs[1]) - sample(before, rngs[0]))
    result = dict(
        zip(
            ("mana_t3", "screw", "commander_by_t4", "payoff_reached"),
            map(delta, np.concatenate(parts, axis=1)),
            strict=True,
        )
    )

    if not any(c.payoff for c in before.library + after.library):
        del result["payoff_reached"]
    return result


def study(config):
    if config.iterations < 2:
        raise ValueError("Paired comparisons require at least two trials")
    decks = {p.stem: load(p.stem) for p in sorted((ROOT / "decks").glob("*.txt"))}
    base = "cedh_blue_farm_base"
    text = (ROOT / "decks" / (base + ".txt")).read_text(encoding="utf-8")
    for label, cut in [("break_line", ORACLE[1]), ("retain_line", "Rite of Flame")]:
        decks[label] = resolve(text.replace("1 " + cut + "\n", "1 Island\n"))
    rows = {}
    for name, entries in decks.items():
        deck = entries[2]
        r = GoldfishSimulator().simulate(deck, config)
        row = dict(
            static=score(entries)["power"],
            sim=score(entries, r),
            mana_t3=r.metrics()["avg_mana_t3"],
            commander_t4=r.commander_curve.by(4),
            payoff_given_hit=r.avg_lens_payoff_turn,
            eligible=any(c.payoff for c in deck.library),
        )
        if row["eligible"]:
            curve = r.payoff_curve
            row.update(
                payoff_rate=curve.by(config.turns),
                payoff_ci=curve.interval(config.turns),
                payoff_t5=curve.by(5),
                median=curve.median,
                waiting=curve.waiting_turns,
            )
        if name.startswith("cedh") or name in ("break_line", "retain_line"):
            present = set(ORACLE) <= {c.name for c in deck.library}
            data = known_line() if present else ComboLookupResponse(deck_hash="line-absent")
            row.update(pair_present=present, one_line=score(entries, r, data)["power"])
            if name == base:
                # Sweep one synthetic input while holding the deck and other metrics fixed.
                baseline = r.mana_by_turn
                sweep = []
                for i in range(260, 400):
                    point = replace(baseline[2], avg_mana=i / 100)
                    probe = replace(r, mana_by_turn=(*baseline[:2], point, *baseline[3:]))
                    result = score(entries, probe)
                    sweep.append([i / 100, result["pillars"]["effective_speed"], result["power"]])
                row["largest_step"] = max(
                    zip(sweep[:-1], sweep[1:], strict=True),
                    key=lambda pair: pair[1][2] - pair[0][2],
                )
                fake = known_line("Card advantage")
                fake.two_card_combos[0].id = "synthetic-outcome-control"
                row["synthetic_nonwin"] = score(entries, r, fake)["power"]
        rows[name] = row
    comparisons = {}
    for name in decks:
        if name.startswith("high_power") or name.endswith("_base"):
            continue
        original = (
            base
            if name in ("break_line", "retain_line")
            else next(key for key in decks if key.endswith("_base") and name.startswith(key[:-4]))
        )
        comparisons[name] = paired(decks[original][2], decks[name][2], config)
    return dict(
        iterations=config.iterations,
        seed=config.seed,
        horizon=config.turns,
        decks=rows,
        changes=comparisons,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--iterations", type=int, default=20000)
    cli.add_argument("--seed", type=int, default=61703)
    cli.add_argument("--turns", type=int, default=10)
    args = cli.parse_args()
    print(json.dumps(study(Config(args.iterations, args.seed, args.turns)), indent=2))
