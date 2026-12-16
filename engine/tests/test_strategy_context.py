"""Public graph regressions for distinguishing relevant events and costs."""

from app.card_intel.signals import profile
from app.card_intel.strategy import graph


def card(name, type_line, text=""):
    return profile(dict(name=name, type_line=type_line, oracle_text=text))


def links(*profiles):
    return {(e.source, e.target, e.channel) for e in graph(profiles).links}


def test_cast_only_receivers_exclude_artifact_lands():
    seat = card("Seat of the Synod", "Artifact Land", "{T}: Add {U}.")
    ring = card("Sol Ring", "Artifact", "{T}: Add {C}{C}.")
    jhoira = card(
        "Jhoira, Weatherlight Captain", "Legendary Creature",
        "Whenever you cast a historic spell, draw a card.",
    )
    sai = card(
        "Sai, Master Thopterist", "Legendary Creature",
        "Whenever you cast an artifact spell, create a 1/1 Thopter artifact creature token.",
    )

    actual = links(seat, ring, jhoira, sai)
    assert ("Seat of the Synod", jhoira.name, "historic") not in actual
    assert ("Seat of the Synod", sai.name, "artifact") not in actual
    assert (ring.name, jhoira.name, "historic") in actual
    assert (ring.name, sai.name, "artifact") in actual


def test_artifact_etb_and_historic_land_play_still_accept_lands():
    seat = card("Seat of the Synod", "Artifact Land")
    disciple = card(
        "Reckless Fireweaver", "Creature",
        "Whenever an artifact you control enters, this creature deals 1 damage to each opponent.",
    )
    history = card(
        "History Probe", "Enchantment",
        "Whenever you play a historic land or cast a historic spell, draw a card.",
    )
    mixed = card(
        "Mixed Probe", "Enchantment",
        "Whenever you cast an artifact spell or an artifact you control enters, draw a card.",
    )

    actual = links(seat, disciple, history, mixed)
    assert (seat.name, disciple.name, "artifact") in actual
    assert (seat.name, history.name, "historic") in actual
    assert (seat.name, mixed.name, "artifact") in actual


def test_blink_rejects_exile_only_entry_and_keeps_draw_entry():
    blink = card(
        "Ephemerate", "Instant",
        "Exile target creature you control, then return it to the battlefield "
        "under its owner's control.",
    )
    leveler = card(
        "Leveler", "Artifact Creature",
        "When this creature enters, exile all cards from your library.",
    )
    seer = card("Cloudkin Seer", "Creature", "When this creature enters, draw a card.")

    actual = links(blink, leveler, seer)
    assert (blink.name, leveler.name, "blink") not in actual
    assert (blink.name, seer.name, "blink") in actual


def test_alternate_demand_on_same_channel_keeps_land_support():
    seat = card("Seat of the Synod", "Artifact Land")
    craft = card(
        "Uthros Research Craft", "Artifact — Spacecraft",
        "3+ | Whenever you cast an artifact spell, draw a card. "
        "Put a charge counter on this Spacecraft.\n12+ | Flying\n"
        "This Spacecraft gets +1/+0 for each artifact you control.",
    )

    demand = [s for s in craft.signals if s.direction == "uses" and s.channel == "artifact"]
    assert len(demand) == 1
    assert "for each artifact you control" in demand[0].evidence
    assert (seat.name, craft.name, "artifact") in links(seat, craft)
