"""Offline regression runner for the simulator and analyzer bridge."""

import argparse
import json
from pathlib import Path

from app.analyzer import SimulationMetricsInput, analyze_deck
from app.api.samples import get_sample_card_catalog
from app.importers.resolver import CardResolver
from app.importers.text_parser import parse_decklist_text
from app.importers.validator import validate_commander_deck
from app.lenses import evaluate_deck_with_lenses
from app.simulator import Config, GoldfishSimulator, from_resolved

ROOT = Path(__file__).parent


def run(path, config):
    parsed = parse_decklist_text(path.read_text(encoding="utf-8"))
    cmds, main, _, issues = CardResolver(get_sample_card_catalog()).resolve_deck(parsed)
    legality = validate_commander_deck(cmds, main, issues)
    if not legality.is_legal:
        raise ValueError(f"{path.stem} {legality.errors}")
    evaluation = evaluate_deck_with_lenses(cmds, main)
    report = GoldfishSimulator().simulate(from_resolved(cmds, main, evaluation), config)
    result = analyze_deck(cmds, main, simulation_metrics=SimulationMetricsInput(**report.metrics()))
    return dict(
        power=result.power_rating,
        building=result.deckbuilding_score,
        official=result.official_bracket.official_bracket,
        effective=result.effective_bracket,
        lenses=sorted(lens.lens_type for lens in evaluation.active_lenses),
        commander_rate=report.commander_cast_rate,
        payoff_rate=report.lens_payoff_rate,
        **report.metrics(),
    )


def differences(name, actual, expected):
    for key, value in expected.items():
        if isinstance(value, dict):
            if actual[key] is None or not value["min"] <= actual[key] <= value["max"]:
                yield f"{name} {key} {actual[key]} outside {value}"
        elif actual[key] != value:
            yield f"{name} {key} {actual[key]} != {value}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--deck", help="Exact fixture stem")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    config = Config(args.iterations, args.seed)
    decks = {p.stem: p for p in sorted((ROOT / "decks").glob("*.txt"))}
    if args.deck and args.deck not in decks:
        parser.error("Unknown fixture")
    results = {k: run(p, config) for k, p in decks.items() if not args.deck or k == args.deck}
    print(json.dumps({"seed": args.seed, "results": results}, indent=2))
    if args.check:
        expected = json.loads((ROOT / "golden.json").read_text(encoding="utf-8"))
        if decks.keys() != expected.keys():
            raise SystemExit("Golden manifest differs from deck files")
        failures = [f for k, r in results.items() for f in differences(k, r, expected[k])]
        if failures:
            raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
