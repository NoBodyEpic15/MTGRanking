from dataclasses import replace

import pytest

from app.card_intel.mechanics import Mana, describe
from app.simulator.mechanics_lab import Board, Permanent, activate, enter, next_turn


def face(text="", types="Artifact"):
    return describe(dict(name="Synthetic", type_line=types, oracle_text=text))[0]


GEAR = face(
    "Equip {1}\nWhenever equipped creature dies, draw two cards.\nEquipped creature gets +1/-1.",
    "Artifact — Equipment",
)
BODY = face("", "Creature — Citizen")
ALTAR = face("Sacrifice a creature: Add {C}{C}.")


def test_front_and_back_stay_separate():
    front, back = describe(
        dict(
            card_faces=[
                dict(name="A", type_line="Creature", oracle_text="Flying"),
                dict(name="B", type_line="Land", oracle_text="{T}: Add {G}."),
            ]
        )
    )
    assert front.unknown == ("Flying",) and not front.abilities
    assert back.abilities[0].effect == Mana("G")
    assert back.abilities[0].evidence == "{T}: Add {G}."


@pytest.mark.parametrize(
    "line",
    [
        "{T}: Add {G}. Spend this mana only to cast creature spells of the chosen type.",
        "{T}: Add {G} for each creature you control.",
        "Sacrifice a creature with flying: Draw two cards.",
        "{T}: Draw a card. Activate only once each turn.",
        "{X}, {T}: Add {C}.",
    ],
)
def test_unmodeled_lines_block_execution(line):
    obj = face("{T}: Add {C}.\n" + line)
    assert obj.unknown == (line,)
    with pytest.raises(ValueError, match="Unmodeled"):
        activate(Board({"a": Permanent(obj)}), "a", 0)


def test_tapped_land_and_sick_creature_wait_for_untap():
    land = face("This land enters tapped.\n{T}: Add {G} or {U}.", "Land")
    elf = face("{T}: Add {G}.", "Creature")
    board = enter(enter(Board({}, pool="R"), "land", land), "elf", elf, toughness=1)
    for uid, index in [("land", 1), ("elf", 0)]:
        with pytest.raises(ValueError, match="Cannot tap"):
            activate(board, uid, index)
    ready = next_turn(board)
    with pytest.raises(ValueError, match="permitted"):
        activate(ready, "land", 1, color="B")
    a, _ = activate(ready, "land", 1, color="U")
    b, _ = activate(a, "elf", 0)
    assert b.pool == "UG" and board.pool == "R"
    with pytest.raises(ValueError, match="Cannot tap"):
        activate(b, "elf", 0)


def test_artifact_can_tap_immediately_but_cannot_double_pay():
    rock = face("{T}: Add {C}.\n{1}, {T}, Sacrifice this artifact: Draw a card.")
    start = enter(Board({}), "rock", rock)
    tapped, _ = activate(start, "rock", 0)
    with pytest.raises(ValueError, match="Cannot tap"):
        activate(tapped, "rock", 1)
    with pytest.raises(ValueError, match="Insufficient"):
        activate(start, "rock", 1)
    assert not start.objects["rock"].tapped and start.draws == 0
    end, events = activate(replace(start, pool="R"), "rock", 1)
    assert events == ("tap", "sacrifice", "graveyard", "draw")
    assert not end.objects and end.draws == 1 and end.pool == ""


def test_color_identity_and_colorless_are_distinct():
    signet = face("{T}: Add one mana of any color in your commander's color identity.")
    board = enter(Board({}), "rock", signet)
    empty, _ = activate(board, "rock", 0)
    assert empty.pool == "" and empty.objects["rock"].tapped
    for invalid in ("C", "R", None):
        with pytest.raises(ValueError, match="permitted"):
            activate(replace(board, identity="UG"), "rock", 0, color=invalid)
    good, _ = activate(replace(board, identity="UG"), "rock", 0, color="G")
    assert good.pool == "G"


def test_colorless_cost_cannot_be_paid_with_colored_mana():
    source = face("{1}{C}, {T}: Draw two cards.")
    board = enter(Board({}, pool="GG"), "a", source)
    with pytest.raises(ValueError, match="Missing"):
        activate(board, "a", 0)
    result, _ = activate(replace(board, pool="CG"), "a", 0)
    assert result.pool == "" and result.draws == 2


def test_alternative_cost_spends_exactly_one_permanent():
    source = face("Sacrifice another artifact or creature: Draw a card.")
    board = Board(
        {
            "source": Permanent(source),
            "servo": Permanent(face("", "Artifact Creature"), 1),
            "other": Permanent(BODY, 1, sacrificable=False),
        }
    )
    for invalid in (None, "other", "source", "gone"):
        with pytest.raises(ValueError, match="illegal sacrifice"):
            activate(board, "source", 0, sacrifice=invalid)
    result, events = activate(board, "source", 0, sacrifice="servo")
    assert events == ("sacrifice", "dies", "draw")
    assert set(result.objects) == {"source", "other"} and result.draws == 1


def equipment_board(toughness):
    return Board(
        {"e": Permanent(GEAR), "c": Permanent(BODY, toughness), "outlet": Permanent(ALTAR)},
        pool="C",
    )


@pytest.mark.parametrize("exile,draws", [(True, 0), (False, 2)])
def test_zero_toughness_is_never_a_sacrifice(exile, draws):
    start = replace(equipment_board(1), exile_instead=exile)
    end, events = activate(start, "e", 0, target="c", sorcery_window=True)
    assert end.draws == draws and end.pool == "" and "c" not in end.objects
    assert end.objects["e"].attached_to is None
    assert "sacrifice" not in events and ("dies" in events) == (not exile)


@pytest.mark.parametrize("exile,draws", [(True, 0), (False, 2)])
def test_external_bonus_then_outlet(exile, draws):
    start = replace(equipment_board(2), exile_instead=exile)
    attached, _ = activate(start, "e", 0, target="c", sorcery_window=True)
    assert attached.draws == 0
    end, events = activate(attached, "outlet", 0, sacrifice="c")
    assert events[0] == "sacrifice" and end.pool == "CC" and end.draws == draws
    assert end.objects["e"].attached_to is None


def test_no_manual_trigger_or_illegal_equip():
    board = equipment_board(1)
    with pytest.raises(ValueError, match="Not an activated"):
        activate(board, "e", 1)
    for target, window in [("c", False), ("outlet", True), ("absent", True)]:
        with pytest.raises(ValueError, match="sorcery"):
            activate(board, "e", 0, target=target, sorcery_window=window)
    assert board.pool == "C" and "c" in board.objects


def test_basic_land_and_mana_creature_can_share_a_board():
    forest = describe({
        "name": "Forest", "type_line": "Basic Land — Forest", "oracle_text": "({T}: Add {G}.)",
    })[0]
    bird = describe({
        "name": "Birds of Paradise", "type_line": "Creature — Bird",
        "oracle_text": "Flying\n{T}: Add one mana of any color.",
    })[0]
    start = enter(Board({}), "forest", forest)
    start = enter(start, "birds", bird, toughness=1)
    assert bird.unknown == ("Flying",) and not bird.blocking_text
    paid, _ = activate(start, "forest", 0)
    assert paid.pool == "G"
    with pytest.raises(ValueError, match="Cannot tap"):
        activate(paid, "birds", 0, color="U")
    after, _ = activate(next_turn(paid), "birds", 0, color="U")
    assert after.pool == "U"


def test_equip_reminder_does_not_hide_unmodeled_equipment_effect():
    equip = "Equip {1} ({1}: Attach to target creature you control. Equip only as a sorcery.)"
    gear = describe({
        "name": "Shuko", "type_line": "Artifact — Equipment",
        "oracle_text": "Equipped creature gets +1/+0.\n" + equip,
    })[0]
    assert not gear.unknown and gear.abilities[1].evidence == equip
    boots = describe({
        "name": "Swiftfoot Boots", "type_line": "Artifact — Equipment",
        "oracle_text": "Equipped creature has hexproof and haste.\n" + equip,
    })[0]
    with pytest.raises(ValueError, match="unmodeled text"):
        enter(Board({}), "boots", boots)


def test_other_effects_still_block_with_recognized_mana_and_keywords():
    rock = describe({
        "name": "Probe", "type_line": "Artifact Creature",
        "oracle_text": "Flying, vigilance\n{T}: Add {C}.\nSpells you cast cost {1} more to cast.",
    })[0]
    assert rock.blocking_text == ("Spells you cast cost {1} more to cast.",)
    with pytest.raises(ValueError, match="Unmodeled board text"):
        activate(Board({"rock": Permanent(rock, 1)}), "rock", 0)
