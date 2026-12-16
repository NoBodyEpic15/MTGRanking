import pytest

from app.card_intel.sacrifice import parse_sacrifice
from app.card_intel.signals import profile


def inspect(text):
    p = profile({"name": "Example", "type_line": "Artifact", "oracle_text": text})
    return p, {s.channel for s in p.signals if s.direction == "provides"}


@pytest.mark.parametrize(
    "line",
    [
        "Target opponent may pay {2} or sacrifice a creature.",
        "Each opponent loses 3 life unless they pay {2} or sacrifice a creature.",
        "Defending player may sacrifice a creature.",
        "Its controller may sacrifice a creature.",
        "Enchanted creature's controller may sacrifice a creature.",
        "As an additional cost to cast this spell, pay {4} or sacrifice an artifact or creature.",
        "Sacrifice an artifact and a creature: Draw a card.",
        "Sacrifice a creature with flying: Draw two cards.",
        "Sacrifice two creatures: Draw two cards.",
    ],
)
def test_no_fallback_on_rejected_cost_or_actor(line):
    p, signals = inspect(line)
    assert p.unparsed_sacrifices and not p.sacrifice_choices
    assert not signals.intersection({"sacrifice_artifact", "sacrifice_creature"})
    assert not any(s.direction == "uses" and s.channel.endswith("_token") for s in p.signals)


def test_separate_actor_and_cost():
    p, signals = inspect("{B}, Sacrifice a creature: Each opponent sacrifices an artifact.")
    assert [c.actor for c in p.sacrifice_choices] == ["controller", "each_opponent"]
    assert "sacrifice_creature" in signals and "sacrifice_artifact" not in signals


def test_shared_and_alternative_costs_round_trip():
    p, signals = inspect(
        "Sacrifice another enchantment or creature: Draw a card. "
        "Any player may activate this ability."
    )
    (c,) = p.sacrifice_choices
    assert c.actor == "any_player" and c.another
    assert c.controller_can_participate
    assert not signals.intersection({"sacrifice_creature", "sacrifice_enchantment"})
    assert c.candidates({"a": {"Enchantment", "Creature"}, "b": {"Creature"}}, source_id="b") == {
        "a"
    }


@pytest.mark.parametrize(
    "line,actor,possible",
    [
        ("Each player sacrifices a creature.", "each_player", True),
        ("Target player sacrifices a creature.", "target_player", True),
        (
            "Whenever a creature you control dies, each other player sacrifices a creature "
            "of their choice.",
            "each_other",
            False,
        ),
        (
            "Draw a card if a creature died this turn. Otherwise, each player sacrifices "
            "a creature of their choice.",
            "each_player",
            True,
        ),
    ],
)
def test_resolution_actor(line, actor, possible):
    p, signals = inspect(line)
    assert p.sacrifice_choices[0].actor == actor
    assert p.sacrifice_choices[0].controller_can_participate == possible
    assert "sacrifice_creature" not in signals


def test_listener_is_not_an_outlet():
    p, signals = inspect("Whenever you sacrifice an artifact, draw a card.")
    assert "sacrifice_artifact" not in signals and not p.sacrifice_choices
    assert any(s.channel == "sacrifice_artifact" and s.direction == "uses" for s in p.signals)


@pytest.mark.parametrize(
    "line",
    [
        "Target player sacrifices a creature of their choice.",
        "Each player sacrifices a creature.",
        "Sacrifice a creature: Draw a card. Any player may activate this ability.",
        "Sacrifice a creature: Draw a card. Only your opponents may activate this ability.",
    ],
)
def test_shared_and_player_effects_do_not_link_to_token_sources(line):
    from app.card_intel.strategy import graph

    source = profile(dict(name="Maker", oracle_text="Create a 1/1 green Plant creature token."))
    listener = profile(
        dict(name="Listener", oracle_text="Whenever you sacrifice a creature, draw a card.")
    )
    p, _ = inspect(line)
    assert p.sacrifice_choices
    result = graph([source, p, listener])
    assert not any(e.channel in {"creature_token", "sacrifice_creature"} for e in result.links)
    controller, _ = inspect(line + "\nSacrifice a creature: Draw a card.")
    assert {e.channel for e in graph([source, controller, listener]).links} >= {
        "creature_token",
        "sacrifice_creature",
    }


@pytest.mark.parametrize(
    "suffix", ["Only your opponents may", "Only opponents can", "Only an opponent may"]
)
def test_opponent_only_activation_preserves_evidence_but_no_reward(suffix):
    from app.card_intel.mechanics import activation_cost

    text = f"{{T}}, Sacrifice a creature: Draw a card. {suffix} activate this ability."
    p, signals = inspect(text)
    (choice,) = p.sacrifice_choices
    assert choice.actor == "opponents_only" and not choice.controller_can_participate
    assert not signals.intersection({"sacrifice_creature", "draw"})
    assert activation_cost(text, text.split(":")[0]) is None


def test_mixed_another_cost_checks_each_candidate_type():
    choice = parse_sacrifice("{2}, Sacrifice an artifact or another creature: Draw a card.")
    assert choice is not None
    assert choice.kinds == ("artifact", "creature")
    assert choice.other_only_kinds == ("creature",)
    assert choice.candidates(
        {"source": {"Creature"}, "other": {"Creature"}}, source_id="source"
    ) == {"other"}
    assert choice.candidates(
        {"source": {"Artifact", "Creature"}}, source_id="source"
    ) == {"source"}


def test_any_opponent_qualifier_masks_controller_payment_and_draw():
    text = "{1}, Sacrifice a creature: Draw a card. Any opponent may activate this ability."
    p, channels = inspect(text)
    assert p.sacrifice_choices[0].actor == "opponents_only"
    assert not channels & {"sacrifice_creature", "draw"}
