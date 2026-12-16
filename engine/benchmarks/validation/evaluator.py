"""Independent evaluator running Levels A-E against read-only production modules."""

from __future__ import annotations

import json
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

from app.card_intel.mechanics import Mana, describe
from app.card_intel.sacrifice import Sacrifice, review_sacrifices
from app.card_intel.signals import extract_profile, profile
from app.card_intel.spells import compile_spell
from app.card_intel.strategy import graph
from app.simulator.mechanics_lab import (
    Board,
    Permanent,
    activate,
    enter,
    next_turn,
    pay_printed_mana,
)
from app.simulator.spell_lab import State, cast, cleanup, counter, resolve, use_permanent
from benchmarks.validation.metrics import aggregate_report
from benchmarks.validation.schema import (
    CaseResult,
    Outcome,
    ValidationCase,
    ValidationReport,
)


def _outcome(
    case: ValidationCase,
    *,
    passed: bool,
    abstained: bool = False,
    false_positive: bool = False,
) -> Outcome:
    """Assign confusion-matrix label. Never mask an observed FP under UNSUPPORTED."""
    if case.polarity == "negative":
        if false_positive:
            return "FP"
        if abstained:
            return "ABSTAIN"
        if passed:
            return "UNSUPPORTED" if case.support_status == "unsupported_mechanic" else "TN"
        return "FP"

    # Positive polarity
    if passed:
        return "TP"
    if abstained:
        return "ABSTAIN"
    if case.support_status == "unsupported_mechanic":
        return "UNSUPPORTED"
    return "FN"


def _eval_a_signal(case: ValidationCase) -> tuple[bool, bool, bool, str, Any]:
    prof = extract_profile(case.source_cards[0])
    signals = prof.signals
    if case.setup.get("include_back_face_signals"):
        signals = list(signals) + list(prof.back_face_signals)

    pairs = {(s.channel, s.direction) for s in signals}
    exp = case.expected
    channel = exp.get("channel")
    direction = exp.get("direction", "provides")
    target_pair = (channel, direction)
    found = target_pair in pairs

    # Optional back-face specific check
    if "back_face_channel" in exp:
        bf_pairs = {(s.channel, s.direction) for s in prof.back_face_signals}
        bf_target = (exp["back_face_channel"], exp.get("back_face_direction", "provides"))
        if case.polarity == "positive":
            found = bf_target in bf_pairs

    if case.polarity == "positive":
        ok = found
        label = (
            (exp["back_face_channel"], exp.get("back_face_direction", "provides"))
            if "back_face_channel" in exp
            else target_pair
        )
        abstained = (
            (not ok)
            and bool(channel and channel.startswith("sacrifice_"))
            and bool(prof.unparsed_sacrifices)
        )
        return ok, abstained, False, f"expected {label} in signals", sorted(pairs)

    # Negative polarity: forbid expected forbidden signal (or any of forbidden_pairs)
    forbidden = [tuple(p) for p in exp.get("forbidden_pairs", [])]
    if channel:
        forbidden.append(target_pair)
    hit = [p for p in forbidden if p in pairs]
    if "back_face_channel" in exp:
        bf_pairs = {(s.channel, s.direction) for s in prof.back_face_signals}
        bf_target = (exp["back_face_channel"], exp.get("back_face_direction", "provides"))
        if bf_target in bf_pairs:
            hit.append(("back_face:" + bf_target[0], bf_target[1]))
    return not hit, False, bool(hit), f"forbade {forbidden}; hits={hit}", sorted(pairs)


def _eval_a_sacrifice_actor(case: ValidationCase) -> tuple[bool, bool, bool, str, Any]:
    prof = extract_profile(case.source_cards[0])
    pairs = {(s.channel, s.direction) for s in prof.signals}
    exp = case.expected

    forbidden = [tuple(p) for p in exp.get("forbidden_pairs", [])]
    bad_hits = [p for p in forbidden if p in pairs]

    if case.polarity == "negative":
        if exp.get("forbidden_controller_choice"):
            ctrl = [c for c in prof.sacrifice_choices if c.actor == "controller"]
            if ctrl:
                bad_hits.append(("sacrifice_choice_actor", "controller"))
        return (
            not bad_hits,
            False,
            bool(bad_hits),
            f"forbade {forbidden}; hits={bad_hits}",
            {
                "signals": sorted(pairs),
                "choices": [asdict(c) for c in prof.sacrifice_choices],
                "unparsed": prof.unparsed_sacrifices,
            },
        )

    expected_actor = exp.get("expected_actor")
    expected_pair = (
        (exp["channel"], exp.get("direction", "provides")) if exp.get("channel") else None
    )
    has_actor = (
        any(c.actor == expected_actor for c in prof.sacrifice_choices) if expected_actor else True
    )
    has_pair = (expected_pair in pairs) if expected_pair else True
    ok = has_actor and has_pair and not bad_hits
    abstained = (not ok) and bool(prof.unparsed_sacrifices) and not bad_hits
    return (
        ok,
        abstained,
        False,
        f"expected actor={expected_actor} pair={expected_pair}",
        {
            "signals": sorted(pairs),
            "choices": [asdict(c) for c in prof.sacrifice_choices],
            "unparsed": prof.unparsed_sacrifices,
        },
    )


def _eval_a_attribute(case: ValidationCase) -> tuple[bool, bool, bool, str, Any]:
    prof = extract_profile(case.source_cards[0])
    obs = {
        "colors_produced": prof.colors_produced,
        "activation_speed": prof.activation_speed,
        "summoning_sick_relevant": prof.summoning_sick_relevant,
        "conditions": prof.conditions,
    }
    exp = case.expected
    field = exp["field"]
    val = obs[field]
    if "equals" in exp:
        match = val == exp["equals"]
    elif "contains_all" in exp:
        match = all(x in (val or []) for x in exp["contains_all"])
    elif "contains_any" in exp:
        match = any(x in (val or []) for x in exp["contains_any"])
    elif "substring" in exp:
        sub = exp["substring"].lower()
        match = any(sub in item.lower() for item in (val or []))
    else:
        raise ValueError(f"Unsupported attribute assertion in {case.id}")

    if case.polarity == "positive":
        return match, False, False, f"expected {field} check {exp}", obs
    # Negative polarity checks for forbidden false flag (e.g. summoning_sick_relevant=True on haste)
    return not match, False, bool(match), f"forbade {field} matching {exp}", obs


def _eval_b_mechanics_describe(case: ValidationCase) -> tuple[bool, bool, bool, str, Any]:
    faces = describe(case.source_cards[0])
    idx = int(case.setup.get("face_index", 0))
    face = faces[idx]
    exp = case.expected
    obs = {
        "abilities": [
            {
                "kind": a.kind,
                "mana": a.cost.mana,
                "tap": a.cost.tap,
                "sacrifice_self": a.cost.sacrifice_self,
                "choice_actor": a.cost.choice.actor if a.cost.choice else None,
                "effect_type": type(a.effect).__name__,
                "spending": asdict(a.effect.spending)
                if isinstance(a.effect, Mana) and a.effect.spending
                else None,
            }
            for a in face.abilities
        ],
        "unknown": list(face.unknown),
    }

    if exp.get("expect_abstain"):
        ok = bool(face.unknown) and not face.abilities
        return ok, False, bool(face.abilities), "expected safe abstention into unknown", obs

    if case.polarity == "negative":
        forbidden_kind = exp.get("forbidden_ability_kind")
        bad = [a for a in face.abilities if a.kind == forbidden_kind] if forbidden_kind else []
        if exp.get("forbidden_controller_choice"):
            bad.extend(
                a
                for a in face.abilities
                if a.cost.choice and a.cost.choice.actor == "controller"
            )
        if exp.get("forbid_all_abilities"):
            bad.extend(face.abilities)
        ok = len(bad) == 0
        abstained = ok and bool(face.unknown)
        return (not bad), False, bool(bad), f"forbade ability match: {exp}", obs

    # Positive checks
    ok = True
    if exp.get("require_no_unknown") and face.unknown:
        ok = False
    for kind in exp.get("required_ability_kinds", []):
        if not any(a.kind == kind for a in face.abilities):
            ok = False
    for eff in exp.get("required_effect_types", []):
        if not any(type(a.effect).__name__ == eff for a in face.abilities):
            ok = False
    if "required_spending_spells" in exp:
        target = tuple(exp["required_spending_spells"])
        if not any(
            isinstance(a.effect, Mana) and a.effect.spending and a.effect.spending.spells == target
            for a in face.abilities
        ):
            ok = False
    if "required_spending_abilities" in exp:
        target = tuple(exp["required_spending_abilities"])
        if not any(
            isinstance(a.effect, Mana)
            and a.effect.spending
            and a.effect.spending.abilities == target
            for a in face.abilities
        ):
            ok = False
    if "min_abilities" in exp and len(face.abilities) < int(exp["min_abilities"]):
        ok = False

    abstained = (not ok) and bool(face.unknown)
    return ok, abstained, False, f"expected {exp}", obs


def _eval_b_sacrifice_review(case: ValidationCase) -> tuple[bool, bool, bool, str, Any]:
    line = case.setup.get("line") or (case.source_cards[0].get("oracle_text") or "")
    rev = review_sacrifices(line)
    obs = {
        "choices": [asdict(c) for c in rev.choices],
        "unparsed": list(rev.unparsed),
    }
    exp = case.expected
    if exp.get("expect_abstain"):
        ok = len(rev.choices) == 0 and len(rev.unparsed) >= 1
        return ok, False, len(rev.choices) > 0, "expected abstention into unparsed", obs

    if case.polarity == "negative":
        actor = exp.get("forbidden_actor", "controller")
        bad = [c for c in rev.choices if c.actor == actor]
        return not bad, False, bool(bad), f"forbade actor={actor}", obs

    ok = len(rev.choices) >= int(exp.get("min_choices", 1))
    if ok and "actor" in exp:
        ok = any(c.actor == exp["actor"] for c in rev.choices)
    if ok and "kinds" in exp:
        target_kinds = tuple(exp["kinds"])
        ok = any(c.kinds == target_kinds for c in rev.choices)
    if ok and "another" in exp:
        ok = any(c.another == bool(exp["another"]) for c in rev.choices)
    if ok and "timing" in exp:
        ok = any(c.timing == exp["timing"] for c in rev.choices)
    abstained = (not ok) and bool(rev.unparsed)
    return ok, abstained, False, f"expected sacrifice review {exp}", obs


def _eval_b_spell_compile(case: ValidationCase) -> tuple[bool, bool, bool, str, Any]:
    spell = compile_spell(case.source_cards[0])
    obs = (
        {
            "compiled": True,
            "quantity": spell.quantity,
            "discard_option": spell.discard_option,
            "sacrifice_kinds": list(spell.sacrifice.kinds) if spell.sacrifice else None,
            "effects": [type(e).__name__ for e in spell.effects],
            "target": (
                {
                    "kinds": list(spell.target.kinds),
                    "excluded": spell.target.excluded,
                    "own_only": spell.target.own_only,
                }
                if spell.target
                else None
            ),
        }
        if spell
        else {"compiled": False}
    )
    exp = case.expected
    if exp.get("expect_abstain"):
        return spell is None, False, spell is not None, "expected unsupported spell abstain", obs
    if case.polarity == "negative":
        return spell is None, False, spell is not None, "forbade compiling unsupported spell", obs
    ok = spell is not None
    if ok and "effects" in exp:
        ok = [type(e).__name__ for e in spell.effects] == exp["effects"]
    if ok and "quantity" in exp:
        ok = spell.quantity == exp["quantity"]
    if ok and "discard_option" in exp:
        ok = spell.discard_option == exp["discard_option"]
    if ok and "sacrifice_kinds" in exp:
        actual_sac = list(spell.sacrifice.kinds) if spell.sacrifice else None
        ok = actual_sac == exp["sacrifice_kinds"]
    if ok and "expect_target" in exp:
        ok = (spell.target is not None) == bool(exp["expect_target"])
    if ok and "target_kinds" in exp:
        ok = spell.target is not None and list(spell.target.kinds) == list(exp["target_kinds"])
    if ok and "target_excluded" in exp:
        ok = spell.target is not None and spell.target.excluded == exp["target_excluded"]
    if ok and "target_own_only" in exp:
        ok = spell.target is not None and spell.target.own_only == bool(exp["target_own_only"])
    abstained = spell is None
    return ok, abstained, False, f"expected compiled spell {exp}", obs


def _eval_c_sacrifice_candidates(case: ValidationCase) -> tuple[bool, bool, bool, str, Any]:
    s = case.setup["sacrifice"]
    choice = Sacrifice(
        actor=s["actor"],
        timing=s["timing"],
        kinds=tuple(s["kinds"]),
        another=bool(s.get("another", False)),
        optional=bool(s.get("optional", False)),
        prefix=s.get("prefix", ""),
        evidence=s.get("evidence", ""),
    )
    available = {k: set(v) for k, v in case.setup["available"].items()}
    result = choice.candidates(available, source_id=case.setup.get("source_id", ""))
    expected_set = set(case.expected.get("candidates", []))
    if case.polarity == "positive":
        ok = result == expected_set
        return ok, False, False, f"expected candidates={sorted(expected_set)}", sorted(result)
    forbidden = set(case.expected.get("forbidden_candidates", []))
    bad = result & forbidden
    return not bad, False, bool(bad), f"forbade candidates={sorted(forbidden)}", sorted(result)


def _run_lab_sequence(case: ValidationCase) -> tuple[Board, list[str], str | None]:
    cards_by_name = {c["name"]: c for c in case.source_cards}
    setup = case.setup
    board = Board(
        objects={},
        pool=setup.get("pool", ""),
        identity=setup.get("identity", ""),
        exile_instead=bool(setup.get("exile_instead", False)),
    )
    # Build initial objects directly if specified
    for item in setup.get("initial_objects", []):
        card = cards_by_name[item["card"]]
        face = describe(card)[int(item.get("face_index", 0))]
        perm = Permanent(
            face=face,
            toughness=item.get("toughness"),
            tapped=bool(item.get("tapped", False)),
            sick=bool(item.get("sick", False)),
            attached_to=item.get("attached_to"),
            sacrificable=bool(item.get("sacrificable", True)),
        )
        board = Board(
            objects={**board.objects, item["uid"]: perm},
            pool=board.pool,
            identity=board.identity,
            draws=board.draws,
            exile_instead=board.exile_instead,
            restricted=board.restricted,
        )

    events: list[str] = []
    for step in setup.get("steps", []):
        op = step["op"]
        try:
            if op == "enter":
                card = cards_by_name[step["card"]]
                face = describe(card)[int(step.get("face_index", 0))]
                board = enter(board, step["uid"], face, toughness=step.get("toughness"))
            elif op == "next_turn":
                board = next_turn(board)
                events.append("next_turn")
            elif op == "activate":
                board, ev = activate(
                    board,
                    step["uid"],
                    int(step.get("index", 0)),
                    target=step.get("target"),
                    sacrifice=step.get("sacrifice"),
                    color=step.get("color"),
                    sorcery_window=bool(step.get("sorcery_window", False)),
                )
                events.extend(ev)
            elif op == "pay_printed_mana":
                card = cards_by_name[step["card"]]
                face = describe(card)[int(step.get("face_index", 0))]
                board = pay_printed_mana(board, face)
                events.append(f"pay:{card['name']}")
            else:
                raise ValueError(f"Unsupported lab op: {op}")
        except ValueError as exc:
            return board, events, str(exc)
    return board, events, None


def _eval_c_lab_legality(case: ValidationCase) -> tuple[bool, bool, bool, str, Any]:
    board, events, err = _run_lab_sequence(case)
    obs = {"events": events, "pool": board.pool, "draws": board.draws, "error": err}
    if case.polarity == "positive":
        ok = err is None
        abstained = (err is not None) and ("Unmodeled" in err or "unknown" in err.lower())
        return ok, abstained, False, "expected entire legal sequence to succeed", obs

    # Negative polarity: expected rejection ValueError!
    if err is None:
        return False, False, True, "expected illegal action to raise ValueError", obs
    expected_sub = case.expected.get("error_substring")
    if expected_sub and expected_sub.lower() not in err.lower():
        if "unmodeled" in err.lower():
            return False, True, False, f"abstained before testing '{expected_sub}'", obs
        return False, False, False, f"wrong error message '{err}', expected '{expected_sub}'", obs
    return True, False, False, f"cleanly rejected with '{err}'", obs


def _eval_d_lab_resolution(case: ValidationCase) -> tuple[bool, bool, bool, str, Any]:
    board, events, err = _run_lab_sequence(case)
    obs = {
        "events": events,
        "pool": board.pool,
        "restricted": [(u, s.spells, s.abilities) for u, s in board.restricted],
        "draws": board.draws,
        "objects": {
            uid: {
                "tapped": p.tapped,
                "sick": p.sick,
                "attached_to": p.attached_to,
            }
            for uid, p in board.objects.items()
        },
        "error": err,
    }
    if err is not None:
        abstained = "Unmodeled" in err or "unknown" in err.lower()
        return False, abstained, False, f"unexpected error: {err}", obs

    exp = case.expected
    checks: list[bool] = []
    if "draws" in exp:
        checks.append(board.draws == int(exp["draws"]))
    if "pool" in exp:
        checks.append(board.pool == exp["pool"])
    if "restricted_count" in exp:
        checks.append(len(board.restricted) == int(exp["restricted_count"]))
    for uid in exp.get("present_uids", []):
        checks.append(uid in board.objects)
    for uid in exp.get("absent_uids", []):
        checks.append(uid not in board.objects)
    for uid, tgt in exp.get("attached_to", {}).items():
        checks.append(uid in board.objects and board.objects[uid].attached_to == tgt)
    for ev in exp.get("events_contain", []):
        checks.append(ev in events)
    for ev in exp.get("events_exclude", []):
        checks.append(ev not in events)

    ok = all(checks)
    if case.polarity == "positive":
        return ok, False, False, f"expected state match {exp}", obs
    # For negative Level D assertions (e.g. exile replacement prevents 'dies' & draws == 0)
    return ok, False, (not ok), f"expected negative safeguard {exp}", obs


def _run_spell_sequence(case: ValidationCase) -> tuple[State, list[str], str | None]:
    cards_by_name = {c["name"]: c for c in case.source_cards}
    setup = case.setup
    board = Board(
        objects={},
        pool=setup.get("pool", ""),
        identity=setup.get("identity", ""),
        exile_instead=bool(setup.get("exile_instead", False)),
    )
    for item in setup.get("initial_objects", []):
        card = cards_by_name[item["card"]]
        face = describe(card)[int(item.get("face_index", 0))]
        perm = Permanent(
            face=face,
            toughness=item.get("toughness"),
            tapped=bool(item.get("tapped", False)),
            sick=bool(item.get("sick", False)),
            attached_to=item.get("attached_to"),
            sacrificable=bool(item.get("sacrificable", True)),
        )
        board = Board(
            objects={**board.objects, item["uid"]: perm},
            pool=board.pool,
            identity=board.identity,
            draws=board.draws,
            exile_instead=board.exile_instead,
            restricted=board.restricted,
        )

    def to_card(name: str):
        raw = cards_by_name[name]
        return compile_spell(raw) or describe(raw)[0]

    state = State(
        board=board,
        hand=tuple(to_card(n) for n in setup.get("hand", [])),
        library=tuple(to_card(n) for n in setup.get("library", [])),
    )
    events: list[str] = []
    for step in setup.get("steps", []):
        op = step["op"]
        try:
            if op == "cast":
                state, ev = cast(
                    state,
                    int(step["index"]),
                    sacrifices=tuple(step.get("sacrifices", [])),
                    discard=step.get("discard"),
                    sorcery_window=bool(step.get("sorcery_window", False)),
                    target=step.get("target"),
                )
                events.extend(ev)
            elif op == "counter":
                state = counter(state, int(step.get("index", 0)))
                events.append("counter")
            elif op == "resolve":
                state, ev = resolve(state)
                events.extend(ev)
            elif op == "cleanup":
                state, ev = cleanup(state)
                events.extend(ev)
            elif op == "next_turn":
                updated_board = next_turn(state.board)
                state = replace(state, board=updated_board)
                events.append("next_turn")
            elif op == "enter":
                card = cards_by_name[step["card"]]
                face = describe(card)[int(step.get("face_index", 0))]
                updated_board = enter(
                    state.board, step["uid"], face, toughness=step.get("toughness")
                )
                state = replace(state, board=updated_board)
                events.append(f"enter:{step['uid']}")
            elif op == "replace_slot":
                card = cards_by_name[step["card"]]
                face = describe(card)[int(step.get("face_index", 0))]
                perm = Permanent(
                    face=face,
                    toughness=step.get("toughness"),
                    tapped=bool(step.get("tapped", False)),
                    sick=bool(step.get("sick", False)),
                    attached_to=step.get("attached_to"),
                    sacrificable=bool(step.get("sacrificable", True)),
                )
                updated_objects = {**state.board.objects, step["uid"]: perm}
                state = replace(state, board=replace(state.board, objects=updated_objects))
                events.append(f"replace_slot:{step['uid']}")
            elif op == "use_permanent":
                state, ev = use_permanent(
                    state,
                    step["uid"],
                    int(step.get("index", 0)),
                    target=step.get("target"),
                    sacrifice=step.get("sacrifice"),
                    color=step.get("color"),
                    sorcery_window=bool(step.get("sorcery_window", False)),
                )
                events.extend(ev)
            else:
                raise ValueError(f"Unsupported spell_lab op: {op}")
        except ValueError as exc:
            return state, events, str(exc)
    return state, events, None


def _eval_spell_lab(case: ValidationCase) -> tuple[bool, bool, bool, str, Any]:
    state, events, err = _run_spell_sequence(case)
    obs = {
        "events": events,
        "draws": state.board.draws,
        "pool": state.board.pool,
        "hand_len": len(state.hand),
        "graveyard_len": len(state.graveyard),
        "exile_len": len(state.exile),
        "stack_len": len(state.stack),
        "lost": state.lost,
        "objects": sorted(state.board.objects),
        "temporary": {
            uid: [p.temporary.power, p.temporary.toughness]
            for uid, p in state.board.objects.items()
        },
        "error": err,
    }
    exp = case.expected
    if case.level == "C_legal_action" and case.polarity == "negative":
        if err is None:
            return False, False, True, "expected illegal spell action to fail", obs
        expected_sub = exp.get("error_substring")
        if expected_sub and expected_sub.lower() not in err.lower():
            if "unmodeled" in err.lower() or "unsupported spell" in err.lower():
                return False, True, False, f"abstained before testing '{expected_sub}'", obs
            return (
                False,
                False,
                False,
                f"wrong error message '{err}', expected '{expected_sub}'",
                obs,
            )
        return True, False, False, f"rejected cleanly with '{err}'", obs
    if err is not None:
        abstained = "Unmodeled" in err or "Unsupported spell" in err
        return False, abstained, False, f"unexpected spell_lab error: {err}", obs
    checks = []
    if "draws" in exp:
        checks.append(state.board.draws == int(exp["draws"]))
    if "pool" in exp:
        checks.append(state.board.pool == exp["pool"])
    if "lost" in exp:
        checks.append(state.lost == bool(exp["lost"]))
    if "hand_len" in exp:
        checks.append(len(state.hand) == int(exp["hand_len"]))
    if "graveyard_len" in exp:
        checks.append(len(state.graveyard) == int(exp["graveyard_len"]))
    if "exile_len" in exp:
        checks.append(len(state.exile) == int(exp["exile_len"]))
    if "stack_len" in exp:
        checks.append(len(state.stack) == int(exp["stack_len"]))
    for uid in exp.get("present_uids", []):
        checks.append(uid in state.board.objects)
    for uid in exp.get("absent_uids", []):
        checks.append(uid not in state.board.objects)
    for uid, tgt in exp.get("attached_to", {}).items():
        checks.append(uid in state.board.objects and state.board.objects[uid].attached_to == tgt)
    for uid, mod in exp.get("temporary", {}).items():
        checks.append(
            uid in state.board.objects
            and [
                state.board.objects[uid].temporary.power,
                state.board.objects[uid].temporary.toughness,
            ]
            == list(mod)
        )
    for ev in exp.get("events_contain", []):
        checks.append(ev in events)
    for ev in exp.get("events_exclude", []):
        checks.append(ev not in events)
    if "events_exact" in exp:
        checks.append(events == list(exp["events_exact"]))
    ok = all(checks)
    return ok, False, (case.polarity == "negative" and not ok), f"expected {exp}", obs


def _eval_e_synergy_graph(case: ValidationCase) -> tuple[bool, bool, bool, str, Any]:
    cmd_indices = set(case.setup.get("commander_indices", []))
    profs = [
        profile(card, commander=(i in cmd_indices))
        for i, card in enumerate(case.source_cards)
    ]
    g = graph(profs, limit=None)
    links = [(link.source, link.target, link.channel) for link in g.links]
    exp = case.expected
    source = exp.get("source")
    target = exp.get("target")
    channels = set(exp.get("channels", []))
    if "channel" in exp:
        channels.add(exp["channel"])

    def matches(edge: tuple[str, str, str]) -> bool:
        s_ok = (not source) or edge[0] == source
        t_ok = (not target) or edge[1] == target
        c_ok = (not channels) or ("*" in channels) or (edge[2] in channels)
        return s_ok and t_ok and c_ok

    matched = [edge for edge in links if matches(edge)]
    obs = {
        "links": links,
        "signals": {p.name: [(s.channel, s.direction) for s in p.signals] for p in profs},
    }

    if case.evaluator_kind == "E_anti_synergy":
        # Currently card_intel has no conflict / anti-synergy model.
        # If the engine ALSO fabricates a positive synergy link between conflicting cards, mark FP!
        false_pos = bool(matched) and bool(exp.get("forbid_positive_link"))
        return False, False, false_pos, "anti-synergy modeling not yet implemented", obs

    if case.polarity == "positive":
        ok = len(matched) > 0
        return ok, False, False, f"expected link ({source} -> {target}, {sorted(channels)})", obs

    return (
        not matched,
        False,
        bool(matched),
        f"forbade link ({source} -> {target}, {sorted(channels)})",
        obs,
    )


EVALUATORS = {
    "A_signal": _eval_a_signal,
    "A_sacrifice_actor": _eval_a_sacrifice_actor,
    "A_attribute": _eval_a_attribute,
    "B_mechanics_describe": _eval_b_mechanics_describe,
    "B_sacrifice_review": _eval_b_sacrifice_review,
    "B_spell_compile": _eval_b_spell_compile,
    "C_sacrifice_candidates": _eval_c_sacrifice_candidates,
    "C_lab_legality": _eval_c_lab_legality,
    "D_lab_resolution": _eval_d_lab_resolution,
    "C_spell_legality": _eval_spell_lab,
    "D_spell_resolution": _eval_spell_lab,
    "E_synergy_graph": _eval_e_synergy_graph,
    "E_anti_synergy": _eval_e_synergy_graph,
}


def load_cases(path: Path) -> list[ValidationCase]:
    files = sorted(path.glob("*.json")) if path.is_dir() else [path]
    loaded: list[ValidationCase] = []
    for f in files:
        raw = json.loads(f.read_text("utf-8"))
        items = raw.get("cases", raw) if isinstance(raw, dict) else raw
        for item in items:
            loaded.append(ValidationCase.model_validate(item))
    return loaded


def evaluate_case(case: ValidationCase) -> CaseResult:
    fn = EVALUATORS.get(case.evaluator_kind)
    if fn is None:
        raise ValueError(f"Unknown evaluator_kind={case.evaluator_kind!r} in case {case.id}")
    passed, abstained, false_positive, reason, observed = fn(case)
    outcome = _outcome(
        case,
        passed=passed,
        abstained=abstained,
        false_positive=false_positive,
    )
    return CaseResult(
        id=case.id,
        title=case.title,
        category=case.category,
        level=case.level,
        polarity=case.polarity,
        support_status=case.support_status,
        evaluator_kind=case.evaluator_kind,
        outcome=outcome,
        passed=outcome in {"TP", "TN"},
        reason=reason,
        observed=observed,
    )


def evaluate_suite(cases: list[ValidationCase], corpus_name: str = "dev") -> ValidationReport:
    results = [evaluate_case(c) for c in cases]
    return aggregate_report(corpus_name, results)
