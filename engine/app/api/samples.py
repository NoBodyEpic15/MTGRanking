"""Curated preloaded sample Commander decks and offline Scryfall card catalog."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.importers.models import CardRecord, ParsedDeck, RawDeckEntry
from app.importers.resolver import InMemoryCardCatalog

router = APIRouter(tags=["samples"])


class SampleDeckSummary(BaseModel):
    """Metadata and pasteable decklist for a preloaded sample deck."""

    id: str
    title: str
    subtitle: str
    target_bracket: int = Field(..., ge=1, le=5)
    commanders: list[str] = Field(default_factory=list)
    color_identity: list[str] = Field(default_factory=list)
    highlight: str
    preview_image_uri: str | None = None
    card_count: int = 100
    decklist_text: str


class SampleDeckListResponse(BaseModel):
    """API response payload for `GET /api/v1/samples`."""

    samples: list[SampleDeckSummary] = Field(default_factory=list)


@dataclass(frozen=True)
class SampleDeckSpec:
    """Internal full specification for a curated sample deck."""

    id: str
    title: str
    subtitle: str
    target_bracket: int
    commanders: tuple[str, ...]
    color_identity: tuple[str, ...]
    highlight: str
    preview_image_uri: str | None
    mainboard: tuple[tuple[str, int], ...]

    @property
    def card_count(self) -> int:
        return len(self.commanders) + sum(qty for _, qty in self.mainboard)

    def to_decklist_text(self) -> str:
        lines = ["COMMANDER:"]
        lines.extend(f"1 {name}" for name in self.commanders)
        lines.append("")
        lines.append("Deck")
        lines.extend(f"{qty} {name}" for name, qty in self.mainboard)
        return "\n".join(lines)

    def to_parsed_deck(self) -> ParsedDeck:
        return ParsedDeck(
            source_type="text",
            deck_name=self.title,
            commanders=[
                RawDeckEntry(name=name, quantity=1, section="commander")
                for name in self.commanders
            ],
            mainboard=[
                RawDeckEntry(name=name, quantity=qty, section="mainboard")
                for name, qty in self.mainboard
            ],
        )

    def to_summary(self) -> SampleDeckSummary:
        return SampleDeckSummary(
            id=self.id,
            title=self.title,
            subtitle=self.subtitle,
            target_bracket=self.target_bracket,
            commanders=list(self.commanders),
            color_identity=list(self.color_identity),
            highlight=self.highlight,
            preview_image_uri=self.preview_image_uri,
            card_count=self.card_count,
            decklist_text=self.to_decklist_text(),
        )


SAMPLE_DECKS: tuple[SampleDeckSpec, ...] = (
    SampleDeckSpec(
        id="precon_simic",
        title="Explorers of the Deep (Upgraded Precon)",
        subtitle="Hakbal Merfolk · Bracket 2 Baseline",
        target_bracket=2,
        commanders=("Hakbal of the Surging Soul",),
        color_identity=("G", "U"),
        highlight=(
            "Simic Merfolk explore & +1/+1 counter synergies with 0 Game Changers, "
            "demonstrating Official Bracket 2 vs. effective table power."
        ),
        preview_image_uri=(
            "https://cards.scryfall.io/art_crop/front/e/7/"
            "e738e675-4fd1-4bc3-97f5-71d0e2fc3f2e.jpg?1783913937"
        ),
        mainboard=(
            ("Kumena, Tyrant of Orazca", 1),
            ("Svyelun of Sea and Sky", 1),
            ("Kopala, Warden of Waves", 1),
            ("Master of the Pearl Trident", 1),
            ("Lord of Atlantis", 1),
            ("Merrow Reejerey", 1),
            ("Vodalian Hexcatcher", 1),
            ("Emperor Mihail II", 1),
            ("Cold-Eyed Selkie", 1),
            ("Nicanzil, Current Conductor", 1),
            ("Topography Tracker", 1),
            ("Xolatoyac, the Smiling Flood", 1),
            ("Deeproot Historian", 1),
            ("Tributary Instructor", 1),
            ("Tishana, Voice of Thunder", 1),
            ("Zegana, Utopian Speaker", 1),
            ("Prime Speaker Zegana", 1),
            ("Benthic Biomancer", 1),
            ("Merfolk Branchwalker", 1),
            ("Jadelight Ranger", 1),
            ("Jadelight Spelunker", 1),
            ("Merfolk Mistbinder", 1),
            ("Merfolk Sovereign", 1),
            ("Merfolk Skydiver", 1),
            ("Mistcaller", 1),
            ("Shapers of Nature", 1),
            ("Stonybrook Banneret", 1),
            ("Seafloor Oracle", 1),
            ("Metallic Mimic", 1),
            ("Kiora's Follower", 1),
            ("Evolution Sage", 1),
            ("Glasspool Mimic", 1),
            ("Singer of Swift Rivers", 1),
            ("Herald of Secret Streams", 1),
            ("Thieving Skydiver", 1),
            ("Merfolk Cave-Diver", 1),
            ("Kiora, Behemoth Beckoner", 1),
            ("Sol Ring", 1),
            ("Arcane Signet", 1),
            ("Simic Signet", 1),
            ("Herald's Horn", 1),
            ("Swiftfoot Boots", 1),
            ("Cultivate", 1),
            ("Kodama's Reach", 1),
            ("Growth Spiral", 1),
            ("Explore", 1),
            ("Rampant Growth", 1),
            ("Kindred Discovery", 1),
            ("Tribute to the World Tree", 1),
            ("Bident of Thassa", 1),
            ("Distant Melody", 1),
            ("Inspiring Call", 1),
            ("Deeproot Waters", 1),
            ("Deeproot Pilgrimage", 1),
            ("Hardened Scales", 1),
            ("Branching Evolution", 1),
            ("Simic Ascendancy", 1),
            ("Beast Within", 1),
            ("Reality Shift", 1),
            ("Rapid Hybridization", 1),
            ("Counterspell", 1),
            ("Wave Goodbye", 1),
            ("Ripples of Potential", 1),
            ("Bala Ged Recovery", 1),
            ("Command Tower", 1),
            ("Vineglimmer Snarl", 1),
            ("Dreamroot Cascade", 1),
            ("Yavimaya Coast", 1),
            ("Flooded Grove", 1),
            ("Temple of Mystery", 1),
            ("Simic Growth Chamber", 1),
            ("Hinterland Harbor", 1),
            ("Unclaimed Territory", 1),
            ("Secluded Courtyard", 1),
            ("Path of Ancestry", 1),
            ("Reliquary Tower", 1),
            ("Rogue's Passage", 1),
            ("Karn's Bastion", 1),
            ("Mosswort Bridge", 1),
            ("Myriad Landscape", 1),
            ("Alchemist's Refuge", 1),
            ("Oran-Rief, the Vastwood", 1),
            ("Island", 9),
            ("Forest", 8),
        ),
    ),
    SampleDeckSpec(
        id="jace_polymorph",
        title="Jace, Multiverse Architect — Polymorph Cheat",
        subtitle="Mono-U Polymorph & Topdeck · POLYMORPH_CHEAT_LENS",
        target_bracket=3,
        commanders=("Jace, Multiverse Architect",),
        color_identity=("U",),
        highlight=(
            "Showcases POLYMORPH_CHEAT_LENS: high-CMC creatures & planeswalkers scored via "
            "Effective CMC (eCMC), noncreature token enablers, plus anti-synergy mana dorks."
        ),
        preview_image_uri=(
            "https://cards.scryfall.io/art_crop/front/5/5/"
            "55cd03d9-2535-4cf3-a8b2-1418e1190f4a.jpg?1789644316"
        ),
        mainboard=(
            ("Jin-Gitaxias, Core Augur", 1),
            ("Jin-Gitaxias, Progress Tyrant", 1),
            ("Hullbreaker Horror", 1),
            ("Nezahal, Primal Tide", 1),
            ("Blightsteel Colossus", 1),
            ("Kozilek, Butcher of Truth", 1),
            ("Ulamog, the Ceaseless Hunger", 1),
            ("Void Winnower", 1),
            ("Consecrated Sphinx", 1),
            ("Agent of Treachery", 1),
            ("Sphinx of the Second Sun", 1),
            ("Stormtide Leviathan", 1),
            ("Emrakul, the Promised End", 1),
            ("Ugin, the Spirit Dragon", 1),
            ("Karn Liberated", 1),
            ("Ornithopter of Paradise", 1),
            ("Silver Myr", 1),
            ("Polymorph", 1),
            ("Proteus Staff", 1),
            ("Mass Polymorph", 1),
            ("Synthetic Destiny", 1),
            ("Reweave", 1),
            ("Shark Typhoon", 1),
            ("Metallurgic Summonings", 1),
            ("Thopter Spy Network", 1),
            ("Retrofitter Foundry", 1),
            ("Trading Post", 1),
            ("Brainstorm", 1),
            ("Scroll Rack", 1),
            ("Ponder", 1),
            ("Preordain", 1),
            ("Sensei's Divining Top", 1),
            ("See Beyond", 1),
            ("Lat-Nam's Legacy", 1),
            ("Mystical Tutor", 1),
            ("Brainstone", 1),
            ("Jace, the Mind Sculptor", 1),
            ("Sol Ring", 1),
            ("Arcane Signet", 1),
            ("Mind Stone", 1),
            ("Thought Vessel", 1),
            ("Fellwar Stone", 1),
            ("Sky Diamond", 1),
            ("Worn Powerstone", 1),
            ("Thran Dynamo", 1),
            ("Gilded Lotus", 1),
            ("Midnight Clock", 1),
            ("Sapphire Medallion", 1),
            ("Wayfarer's Bauble", 1),
            ("Rhystic Study", 1),
            ("Mystic Remora", 1),
            ("Counterspell", 1),
            ("Arcane Denial", 1),
            ("Swan Song", 1),
            ("Pongify", 1),
            ("Rapid Hybridization", 1),
            ("Reality Shift", 1),
            ("Resculpt", 1),
            ("Evacuation", 1),
            ("Sink into Stupor", 1),
            ("Sea Gate Restoration", 1),
            ("Lightning Greaves", 1),
            ("Swiftfoot Boots", 1),
            ("Reliquary Tower", 1),
            ("Mystic Sanctuary", 1),
            ("Halimar Depths", 1),
            ("Castle Vantress", 1),
            ("Otawara, Soaring City", 1),
            ("Lonely Sandbar", 1),
            ("Nykthos, Shrine to Nyx", 1),
            ("Mishra's Factory", 1),
            ("Blinkmoth Nexus", 1),
            ("Inkmoth Nexus", 1),
            ("Faerie Conclave", 1),
            ("Mutavault", 1),
            ("Fountainport", 1),
            ("Springjack Pasture", 1),
            ("Urza's Saga", 1),
            ("War Room", 1),
            ("Island", 20),
        ),
    ),
    SampleDeckSpec(
        id="cedh_blue_farm",
        title="Blue Farm — Tymna & Kraum (cEDH)",
        subtitle="4-Color Turbo Naus · Bracket 5 Unlimited",
        target_bracket=5,
        commanders=("Tymna the Weaver", "Kraum, Ludevic's Opus"),
        color_identity=("W", "U", "B", "R"),
        highlight=(
            "Partner commanders activating COMMAND_ZONE_VALUE_LENS, permanent fast-mana "
            "Game Changers, dense stack interaction, and Thassa's Oracle / Breach combos."
        ),
        preview_image_uri=(
            "https://cards.scryfall.io/art_crop/front/b/c/"
            "bc7cbe9b-324e-42b8-94e2-36e91cb32163.jpg?1783937081"
        ),
        mainboard=(
            ("Thassa's Oracle", 1),
            ("Demonic Consultation", 1),
            ("Tainted Pact", 1),
            ("Underworld Breach", 1),
            ("Brain Freeze", 1),
            ("Lion's Eye Diamond", 1),
            ("Ad Nauseam", 1),
            ("Mnemonic Betrayal", 1),
            ("Praetor's Grasp", 1),
            ("Sol Ring", 1),
            ("Chrome Mox", 1),
            ("Mox Diamond", 1),
            ("Mox Opal", 1),
            ("Mana Vault", 1),
            ("Lotus Petal", 1),
            ("Arcane Signet", 1),
            ("Fellwar Stone", 1),
            ("Talisman of Dominance", 1),
            ("Talisman of Progress", 1),
            ("Dark Ritual", 1),
            ("Cabal Ritual", 1),
            ("Rite of Flame", 1),
            ("Culling the Weak", 1),
            ("Jeska's Will", 1),
            ("Simian Spirit Guide", 1),
            ("Ragavan, Nimble Pilferer", 1),
            ("Lotho, Corrupt Shirriff", 1),
            ("Smothering Tithe", 1),
            ("Demonic Tutor", 1),
            ("Vampiric Tutor", 1),
            ("Imperial Seal", 1),
            ("Enlightened Tutor", 1),
            ("Mystical Tutor", 1),
            ("Gamble", 1),
            ("Intuition", 1),
            ("Wishclaw Talisman", 1),
            ("Rhystic Study", 1),
            ("Mystic Remora", 1),
            ("Esper Sentinel", 1),
            ("Orcish Bowmasters", 1),
            ("Faerie Mastermind", 1),
            ("Pollywog Prodigy", 1),
            ("Necropotence", 1),
            ("Wheel of Fortune", 1),
            ("Windfall", 1),
            ("The One Ring", 1),
            ("Brainstorm", 1),
            ("Gitaxian Probe", 1),
            ("Drannith Magistrate", 1),
            ("Opposition Agent", 1),
            ("Grand Abolisher", 1),
            ("Ranger-Captain of Eos", 1),
            ("Silence", 1),
            ("Force of Will", 1),
            ("Force of Negation", 1),
            ("Fierce Guardianship", 1),
            ("Deflecting Swat", 1),
            ("Deadly Rollick", 1),
            ("Flusterstorm", 1),
            ("Swan Song", 1),
            ("Mental Misstep", 1),
            ("Pact of Negation", 1),
            ("An Offer You Can't Refuse", 1),
            ("Mindbreak Trap", 1),
            ("Pyroblast", 1),
            ("Swords to Plowshares", 1),
            ("Chain of Vapor", 1),
            ("Cyclonic Rift", 1),
            ("Sevinne's Reclamation", 1),
            ("Birgi, God of Storytelling", 1),
            ("Ancient Tomb", 1),
            ("Gemstone Caverns", 1),
            ("City of Brass", 1),
            ("Mana Confluence", 1),
            ("Exotic Orchard", 1),
            ("Command Tower", 1),
            ("Underground Sea", 1),
            ("Volcanic Island", 1),
            ("Tundra", 1),
            ("Scrubland", 1),
            ("Badlands", 1),
            ("Plateau", 1),
            ("Polluted Delta", 1),
            ("Flooded Strand", 1),
            ("Bloodstained Mire", 1),
            ("Scalding Tarn", 1),
            ("Marsh Flats", 1),
            ("Arid Mesa", 1),
            ("Misty Rainforest", 1),
            ("Verdant Catacombs", 1),
            ("Windswept Heath", 1),
            ("Watery Grave", 1),
            ("Steam Vents", 1),
            ("Hallowed Fountain", 1),
            ("Blood Crypt", 1),
            ("Otawara, Soaring City", 1),
            ("Training Center", 1),
            ("Morphic Pool", 1),
        ),
    ),
)

_SAMPLE_DECK_BY_ID: dict[str, SampleDeckSpec] = {spec.id: spec for spec in SAMPLE_DECKS}


_SAMPLE_CARD_DICTS: tuple[dict[str, Any], ...] = (
    {
        'oracle_id': '981b0e21-e5e6-4a1e-bfde-679d56623f7f',
        'name': 'Ad Nauseam',
        'name_normalized': 'ad nauseam',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}{B}{B}',
        'cmc': 5.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Reveal the top card of your library and put that card into y'
            'our hand. You lose life equal to its mana value. You may rep'
            'eat this process any number of times.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1355,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/9/a9f2c53e-ff58-4aa8'
                '-89a6-4f45628cc571.jpg?1783930188'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/9/a9f2c53e-ff58-4aa'
                '8-89a6-4f45628cc571.jpg?1783930188'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/9/a9f2c53e-ff58-4'
                'aa8-89a6-4f45628cc571.jpg?1783930188'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '4cd82c7a-86df-4d29-b578-c009208c0d4b',
        'name': 'Agent of Treachery',
        'name_normalized': 'agent of treachery',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{5}{U}{U}',
        'cmc': 7.0,
        'type_line': 'Creature — Human Rogue',
        'oracle_text': (
            'When this creature enters, gain control of target permanent.'
            '\nAt the beginning of your end step, if you control three or '
            "more permanents you don't own, draw three cards."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 2118,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/c/cc6686e6-4535-49be'
                '-b0b3-e76464656cd2.jpg?1783933017'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/c/cc6686e6-4535-49b'
                'e-b0b3-e76464656cd2.jpg?1783933017'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/c/cc6686e6-4535-4'
                '9be-b0b3-e76464656cd2.jpg?1783933017'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '357ed28b-899f-404b-94ff-6fb2ef81d87b',
        'name': "Alchemist's Refuge",
        'name_normalized': "alchemist's refuge",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}: Add {C}.\n{G}{U}, {T}: You may cast spells this turn as '
            'though they had flash.'
        ),
        'colors': [],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1122,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/3/6/36a11c11-1ea9-48e2'
                '-b1bc-49cba1390620.jpg?1783903737'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/3/6/36a11c11-1ea9-48e'
                '2-b1bc-49cba1390620.jpg?1783903737'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/3/6/36a11c11-1ea9-4'
                '8e2-b1bc-49cba1390620.jpg?1783903737'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '234a734b-ba28-4f1b-9d01-3c3e7d516590',
        'name': "An Offer You Can't Refuse",
        'name_normalized': "an offer you can't refuse",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Counter target noncreature spell. Its controller creates two'
            ' Treasure tokens. (They\'re artifacts with "{T}, Sacrifice th'
            'is token: Add one mana of any color.")'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Treasure'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 33,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/8/a829747f-cf9b-4d81'
                '-ba66-9f0630ed4565.jpg?1783909078'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/8/a829747f-cf9b-4d8'
                '1-ba66-9f0630ed4565.jpg?1783909078'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/8/a829747f-cf9b-4'
                'd81-ba66-9f0630ed4565.jpg?1783909078'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '23467047-6dba-4498-b783-1ebc4f74b8c2',
        'name': 'Ancient Tomb',
        'name_normalized': 'ancient tomb',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': '{T}: Add {C}{C}. This land deals 2 damage to you.',
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 70,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/d/bd3d4b4b-cf31-4f89'
                '-8140-9650edb03c7b.jpg?1797249743'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/d/bd3d4b4b-cf31-4f8'
                '9-8140-9650edb03c7b.jpg?1797249743'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/d/bd3d4b4b-cf31-4'
                'f89-8140-9650edb03c7b.jpg?1797249743'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': 'ab1cc360-b9de-48d9-9983-4dfe4a7d2a37',
        'name': 'Arcane Denial',
        'name_normalized': 'arcane denial',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Counter target spell. Its controller may draw up to two card'
            "s at the beginning of the next turn's upkeep.\nYou draw a car"
            "d at the beginning of the next turn's upkeep."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 52,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/e/5eb843ef-b223-40d0'
                '-a461-54b16d188d0e.jpg?1783903242'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/e/5eb843ef-b223-40d'
                '0-a461-54b16d188d0e.jpg?1783903242'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/e/5eb843ef-b223-4'
                '0d0-a461-54b16d188d0e.jpg?1783903242'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '0bc7f093-bef0-4f1a-852c-4b75ebf54838',
        'name': 'Arcane Signet',
        'name_normalized': 'arcane signet',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact',
        'oracle_text': "{T}: Add one mana of any color in your commander's color identity.",
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 3,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/7/9/795df2ee-fbfc-4961'
                '-852c-e3ec50cc52da.jpg?1793021117'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/7/9/795df2ee-fbfc-496'
                '1-852c-e3ec50cc52da.jpg?1793021117'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/7/9/795df2ee-fbfc-4'
                '961-852c-e3ec50cc52da.jpg?1793021117'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c5acf2a5-40f4-433d-a74d-1cb56c521464',
        'name': 'Arid Mesa',
        'name_normalized': 'arid mesa',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}, Pay 1 life, Sacrifice this land: Search your library fo'
            'r a Mountain or Plains card, put it onto the battlefield, then shuffle.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 55,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/2/5/25ac5405-df7b-4097'
                '-914a-022cb18e20d4.jpg?1783926797'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/2/5/25ac5405-df7b-409'
                '7-914a-022cb18e20d4.jpg?1783926797'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/2/5/25ac5405-df7b-4'
                '097-914a-022cb18e20d4.jpg?1783926797'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '13ff3222-91cb-4796-a34e-899ed817694c',
        'name': 'Badlands',
        'name_normalized': 'badlands',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land — Swamp Mountain',
        'oracle_text': '({T}: Add {B} or {R}.)',
        'colors': [],
        'color_identity': ['B', 'R'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 371,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/7/3/73403d04-fe97-4830'
                '-8b80-16dd1a1a6cc1.jpg?1783939227'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/7/3/73403d04-fe97-483'
                '0-8b80-16dd1a1a6cc1.jpg?1783939227'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/7/3/73403d04-fe97-4'
                '830-8b80-16dd1a1a6cc1.jpg?1783939227'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'd2075f58-b0e9-4e85-b7e6-0523a27a1d5b',
        'name': 'Bala Ged Recovery // Bala Ged Sanctuary',
        'name_normalized': 'bala ged recovery // bala ged sanctuary',
        'front_face_name': 'Bala Ged Recovery',
        'layout': 'modal_dfc',
        'mana_cost': '{2}{G}',
        'cmc': 3.0,
        'type_line': 'Sorcery // Land',
        'oracle_text': (
            'Return target card from your graveyard to your hand.\n//\nThis'
            ' land enters tapped.\n{T}: Add {G}.'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 321,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/5/c5cb3052-358d-44a7'
                '-8cfd-cd31b236494a.jpg?1783929347'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/5/c5cb3052-358d-44a'
                '7-8cfd-cd31b236494a.jpg?1783929347'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/5/c5cb3052-358d-4'
                '4a7-8cfd-cd31b236494a.jpg?1783929347'
            ),
        },
        'card_faces': [
            {
                'name': 'Bala Ged Recovery',
                'mana_cost': '{2}{G}',
                'type_line': 'Sorcery',
                'oracle_text': 'Return target card from your graveyard to your hand.',
                'image_uris': {
                    'small': (
                        'https://cards.scryfall.io/small/front/c/5/c5cb3052-358d-44a7'
                        '-8cfd-cd31b236494a.jpg?1783929347'
                    ),
                    'normal': (
                        'https://cards.scryfall.io/normal/front/c/5/c5cb3052-358d-44a'
                        '7-8cfd-cd31b236494a.jpg?1783929347'
                    ),
                    'art_crop': (
                        'https://cards.scryfall.io/art_crop/front/c/5/c5cb3052-358d-4'
                        '4a7-8cfd-cd31b236494a.jpg?1783929347'
                    ),
                },
            },
            {
                'name': 'Bala Ged Sanctuary',
                'mana_cost': None,
                'type_line': 'Land',
                'oracle_text': (
                    'This land enters tapped.\n{T}: Add {G}.'
                ),
                'image_uris': {
                    'small': (
                        'https://cards.scryfall.io/small/back/c/5/c5cb3052-358d-44a7-'
                        '8cfd-cd31b236494a.jpg?1783929347'
                    ),
                    'normal': (
                        'https://cards.scryfall.io/normal/back/c/5/c5cb3052-358d-44a7'
                        '-8cfd-cd31b236494a.jpg?1783929347'
                    ),
                    'art_crop': (
                        'https://cards.scryfall.io/art_crop/back/c/5/c5cb3052-358d-44'
                        'a7-8cfd-cd31b236494a.jpg?1783929347'
                    ),
                },
            },
        ],
        'oracle_tags': [],
    },
    {
        'oracle_id': '7735eeba-693b-47e2-bd51-414379cf1016',
        'name': 'Beast Within',
        'name_normalized': 'beast within',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{G}',
        'cmc': 3.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Destroy target permanent. Its controller creates a 3/3 green Beast creature token.'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 25,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/9/1929cf4b-0d18-4f7d'
                '-a631-621a378ff015.jpg?1793281367'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/9/1929cf4b-0d18-4f7'
                'd-a631-621a378ff015.jpg?1793281367'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/9/1929cf4b-0d18-4'
                'f7d-a631-621a378ff015.jpg?1793281367'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'b9000917-4f09-42f4-ae85-fc1ac7571d93',
        'name': 'Benthic Biomancer',
        'name_normalized': 'benthic biomancer',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}',
        'cmc': 1.0,
        'type_line': 'Creature — Merfolk Wizard Mutant',
        'oracle_text': (
            '{1}{U}: Adapt 1. (If this creature has no +1/+1 counters on '
            'it, put a +1/+1 counter on it.)\nWhenever one or more +1/+1 c'
            'ounters are put on this creature, draw a card, then discard a card.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Adapt'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 5359,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/8/b83dd3a5-d9cc-470d'
                '-a9d0-bf9d270e9eb6.jpg?1783913890'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/8/b83dd3a5-d9cc-470'
                'd-a9d0-bf9d270e9eb6.jpg?1783913890'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/8/b83dd3a5-d9cc-4'
                '70d-a9d0-bf9d270e9eb6.jpg?1783913890'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'e1afaef7-9fa3-4662-a95f-adfb0da9fd11',
        'name': 'Bident of Thassa',
        'name_normalized': 'bident of thassa',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}{U}',
        'cmc': 4.0,
        'type_line': 'Legendary Enchantment Artifact',
        'oracle_text': (
            'Whenever a creature you control deals combat damage to a pla'
            'yer, you may draw a card.\n{1}{U}, {T}: Creatures your oppone'
            'nts control attack this turn if able.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 457,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/4/94751d5e-7693-44af'
                '-b1b5-e440677dc7a2.jpg?1783913890'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/4/94751d5e-7693-44a'
                'f-b1b5-e440677dc7a2.jpg?1783913890'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/4/94751d5e-7693-4'
                '4af-b1b5-e440677dc7a2.jpg?1783913890'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'fb81e4d3-1d8c-4779-be62-87cf49277e51',
        'name': 'Birgi, God of Storytelling // Harnfel, Horn of Bounty',
        'name_normalized': 'birgi, god of storytelling // harnfel, horn of bounty',
        'front_face_name': 'Birgi, God of Storytelling',
        'layout': 'modal_dfc',
        'mana_cost': '{2}{R} // {4}{R}',
        'cmc': 3.0,
        'type_line': 'Legendary Creature — God // Legendary Artifact',
        'oracle_text': (
            'Whenever you cast a spell, add {R}. Until end of turn, you d'
            "on't lose this mana as steps and phases end.\nCreatures you c"
            'ontrol can boast twice during each of your turns rather than'
            ' once.\n//\nDiscard a card: Exile the top two cards of your li'
            'brary. You may play those cards this turn.'
        ),
        'colors': ['R'],
        'color_identity': ['R'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 512,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/4/44657ab1-0a6a-4a5f'
                '-9688-86f239083821.jpg?1783928241'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/4/44657ab1-0a6a-4a5'
                'f-9688-86f239083821.jpg?1783928241'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/4/44657ab1-0a6a-4'
                'a5f-9688-86f239083821.jpg?1783928241'
            ),
        },
        'card_faces': [
            {
                'name': 'Birgi, God of Storytelling',
                'mana_cost': '{2}{R}',
                'type_line': 'Legendary Creature — God',
                'oracle_text': (
                    'Whenever you cast a spell, add {R}. Until end of turn, you d'
                    "on't lose this mana as steps and phases end.\nCreatures you c"
                    'ontrol can boast twice during each of your turns rather than once.'
                ),
                'image_uris': {
                    'small': (
                        'https://cards.scryfall.io/small/front/4/4/44657ab1-0a6a-4a5f'
                        '-9688-86f239083821.jpg?1783928241'
                    ),
                    'normal': (
                        'https://cards.scryfall.io/normal/front/4/4/44657ab1-0a6a-4a5'
                        'f-9688-86f239083821.jpg?1783928241'
                    ),
                    'art_crop': (
                        'https://cards.scryfall.io/art_crop/front/4/4/44657ab1-0a6a-4'
                        'a5f-9688-86f239083821.jpg?1783928241'
                    ),
                },
            },
            {
                'name': 'Harnfel, Horn of Bounty',
                'mana_cost': '{4}{R}',
                'type_line': 'Legendary Artifact',
                'oracle_text': (
                    'Discard a card: Exile the top two cards of your library. You'
                    ' may play those cards this turn.'
                ),
                'image_uris': {
                    'small': (
                        'https://cards.scryfall.io/small/back/4/4/44657ab1-0a6a-4a5f-'
                        '9688-86f239083821.jpg?1783928241'
                    ),
                    'normal': (
                        'https://cards.scryfall.io/normal/back/4/4/44657ab1-0a6a-4a5f'
                        '-9688-86f239083821.jpg?1783928241'
                    ),
                    'art_crop': (
                        'https://cards.scryfall.io/art_crop/back/4/4/44657ab1-0a6a-4a'
                        '5f-9688-86f239083821.jpg?1783928241'
                    ),
                },
            },
        ],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'e80772e2-8623-4094-81a2-70828b2b151c',
        'name': 'Blightsteel Colossus',
        'name_normalized': 'blightsteel colossus',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{12}',
        'cmc': 12.0,
        'type_line': 'Artifact Creature — Phyrexian Golem',
        'oracle_text': (
            'Trample, infect, indestructible\nIf Blightsteel Colossus woul'
            'd be put into a graveyard from anywhere, reveal Blightsteel '
            "Colossus and shuffle it into its owner's library instead."
        ),
        'colors': [],
        'color_identity': [],
        'keywords': ['Indestructible', 'Trample', 'Infect'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 940,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/8/18adbda4-8d36-47cd'
                '-afbc-c785aaa8ed80.jpg?1783930118'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/8/18adbda4-8d36-47c'
                'd-afbc-c785aaa8ed80.jpg?1783930118'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/8/18adbda4-8d36-4'
                '7cd-afbc-c785aaa8ed80.jpg?1783930118'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '40d45c02-6416-4e19-8fe3-0ddadf5ba627',
        'name': 'Blinkmoth Nexus',
        'name_normalized': 'blinkmoth nexus',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}: Add {C}.\n{1}: This land becomes a 1/1 Blinkmoth artifac'
            "t creature with flying until end of turn. It's still a land."
            '\n{1}, {T}: Target Blinkmoth creature gets +1/+1 until end of turn.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 3163,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/3/a/3ac535c1-9ef3-45b5'
                '-8959-7e79589d47ad.jpg?1783930087'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/3/a/3ac535c1-9ef3-45b'
                '5-8959-7e79589d47ad.jpg?1783930087'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/3/a/3ac535c1-9ef3-4'
                '5b5-8959-7e79589d47ad.jpg?1783930087'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '43985bbc-a0f6-4812-984e-392bc8562633',
        'name': 'Blood Crypt',
        'name_normalized': 'blood crypt',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land — Swamp Mountain',
        'oracle_text': (
            '({T}: Add {B} or {R}.)\nAs this land enters, you may pay 2 li'
            "fe. If you don't, it enters tapped."
        ),
        'colors': [],
        'color_identity': ['B', 'R'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 65,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/b/1b7eb998-3ec0-4cbc'
                '-a416-5a1e3e5a7316.jpg?1784036817'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/b/1b7eb998-3ec0-4cb'
                'c-a416-5a1e3e5a7316.jpg?1784036817'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/b/1b7eb998-3ec0-4'
                'cbc-a416-5a1e3e5a7316.jpg?1784036817'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'fc0707c7-d504-4ccf-a0d2-3eb6e26e7a57',
        'name': 'Bloodstained Mire',
        'name_normalized': 'bloodstained mire',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}, Pay 1 life, Sacrifice this land: Search your library fo'
            'r a Swamp or Mountain card, put it onto the battlefield, then shuffle.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 42,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/7/579743fe-f71e-4cb2'
                '-8629-d6b02ed1591d.jpg?1783911241'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/7/579743fe-f71e-4cb'
                '2-8629-d6b02ed1591d.jpg?1783911241'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/7/579743fe-f71e-4'
                'cb2-8629-d6b02ed1591d.jpg?1783911241'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '464c0150-3dbc-403b-9ada-fef25ab1f29d',
        'name': 'Brain Freeze',
        'name_normalized': 'brain freeze',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Target player mills three cards.\nStorm (When you cast this s'
            'pell, copy it for each spell cast before it this turn. You m'
            'ay choose new targets for the copies.)'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Storm', 'Mill'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 775,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/3/a/3a2d7cf9-dddb-4de3'
                '-b4f2-c52e3ec8fb4b.jpg?1783939313'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/3/a/3a2d7cf9-dddb-4de'
                '3-b4f2-c52e3ec8fb4b.jpg?1783939313'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/3/a/3a2d7cf9-dddb-4'
                'de3-b4f2-c52e3ec8fb4b.jpg?1783939313'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'ffac1923-99d0-48e6-b1e7-168e5c324a80',
        'name': 'Brainstone',
        'name_normalized': 'brainstone',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}',
        'cmc': 1.0,
        'type_line': 'Artifact',
        'oracle_text': (
            '{2}, {T}, Sacrifice this artifact: Draw three cards, then pu'
            't two cards from your hand on top of your library in any order.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4742,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/e/6e86ad39-2a90-466d'
                '-b188-056216429f4e.jpg?1783909587'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/e/6e86ad39-2a90-466'
                'd-b188-056216429f4e.jpg?1783909587'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/e/6e86ad39-2a90-4'
                '66d-b188-056216429f4e.jpg?1783909587'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '36cd2364-d113-47d1-b2c4-b088d9eb88dd',
        'name': 'Brainstorm',
        'name_normalized': 'brainstorm',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Draw three cards, then put two cards from your hand on top o'
            'f your library in any order.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 73,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/e/1ede3080-8c47-48a0'
                '-b757-92c3fa91fac0.jpg?1793281332'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/e/1ede3080-8c47-48a'
                '0-b757-92c3fa91fac0.jpg?1793281332'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/e/1ede3080-8c47-4'
                '8a0-b757-92c3fa91fac0.jpg?1793281332'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '28fe909b-06e0-424c-9f75-c824a25f5865',
        'name': 'Branching Evolution',
        'name_normalized': 'branching evolution',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{G}',
        'cmc': 3.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'If one or more +1/+1 counters would be put on a creature you'
            ' control, twice that many +1/+1 counters are put on that creature instead.'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 380,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/0/c0f1a736-8b12-4f58'
                '-a031-bf1733f65c51.jpg?1783911212'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/0/c0f1a736-8b12-4f5'
                '8-a031-bf1733f65c51.jpg?1783911212'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/0/c0f1a736-8b12-4'
                'f58-a031-bf1733f65c51.jpg?1783911212'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '5b5bf1fa-6502-4790-b66b-f0f8504ebc7c',
        'name': 'Cabal Ritual',
        'name_normalized': 'cabal ritual',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{B}',
        'cmc': 2.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Add {B}{B}{B}.\nThreshold — Add {B}{B}{B}{B}{B} instead if th'
            'ere are seven or more cards in your graveyard.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': ['Threshold'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 431,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/5/a5d85875-22da-4054'
                '-ae42-e85b472a6d5d.jpg?1783939296'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/5/a5d85875-22da-405'
                '4-ae42-e85b472a6d5d.jpg?1783939296'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/5/a5d85875-22da-4'
                '054-ae42-e85b472a6d5d.jpg?1783939296'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': 'cdf41cf4-4e77-453d-be5b-0abbbd358934',
        'name': 'Castle Vantress',
        'name_normalized': 'castle vantress',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'This land enters tapped unless you control an Island.\n{T}: A'
            'dd {U}.\n{2}{U}{U}, {T}: Scry 2.'
        ),
        'colors': [],
        'color_identity': ['U'],
        'keywords': ['Scry'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1046,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/d/e/dead85f7-865c-4f7d'
                '-ad6c-014d4e90f8be.jpg?1783909579'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/d/e/dead85f7-865c-4f7'
                'd-ad6c-014d4e90f8be.jpg?1783909579'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/d/e/dead85f7-865c-4'
                'f7d-ad6c-014d4e90f8be.jpg?1783909579'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '2167ac25-d042-4b48-b770-8b94acc1a965',
        'name': 'Chain of Vapor',
        'name_normalized': 'chain of vapor',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            "Return target nonland permanent to its owner's hand. Then th"
            "at permanent's controller may sacrifice a land of their choi"
            'ce. If the player does, they may copy this spell and may cho'
            'ose a new target for that copy.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 991,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/3/8/38f741bf-13ee-4384'
                '-98ab-27833ebb9f6d.jpg?1783937074'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/3/8/38f741bf-13ee-438'
                '4-98ab-27833ebb9f6d.jpg?1783937074'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/3/8/38f741bf-13ee-4'
                '384-98ab-27833ebb9f6d.jpg?1783937074'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'ec3d4466-547c-4e02-b1b5-a156ec4637e9',
        'name': 'Chrome Mox',
        'name_normalized': 'chrome mox',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{0}',
        'cmc': 0.0,
        'type_line': 'Artifact',
        'oracle_text': (
            'Imprint — When this artifact enters, you may exile a nonarti'
            'fact, nonland card from your hand.\n{T}: Add one mana of any '
            "of the exiled card's colors."
        ),
        'colors': [],
        'color_identity': [],
        'keywords': ['Imprint'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 156,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/3/f340cbf7-5bbe-45b9'
                '-a4bf-d1caa500ff93.jpg?1783930116'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/3/f340cbf7-5bbe-45b'
                '9-a4bf-d1caa500ff93.jpg?1783930116'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/3/f340cbf7-5bbe-4'
                '5b9-a4bf-d1caa500ff93.jpg?1783930116'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': 'f25351e3-539b-4bbc-b92d-6480acf4d722',
        'name': 'City of Brass',
        'name_normalized': 'city of brass',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'Whenever this land becomes tapped, it deals 1 damage to you.'
            '\n{T}: Add one mana of any color.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 92,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/2/c21565d0-fc40-4d89'
                '-9b27-87c03385e0af.jpg?1783904153'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/2/c21565d0-fc40-4d8'
                '9-9b27-87c03385e0af.jpg?1783904153'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/2/c21565d0-fc40-4'
                'd89-9b27-87c03385e0af.jpg?1783904153'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'f33cd975-ab70-4209-a6d8-e0d727772bf2',
        'name': 'Cold-Eyed Selkie',
        'name_normalized': 'cold-eyed selkie',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{G/U}{G/U}',
        'cmc': 3.0,
        'type_line': 'Creature — Merfolk Rogue',
        'oracle_text': (
            "Islandwalk (This creature can't be blocked as long as defend"
            'ing player controls an Island.)\nWhenever this creature deals'
            ' combat damage to a player, you may draw that many cards.'
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': ['Landwalk', 'Islandwalk'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 2198,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/c/8c39dc54-611e-48a8'
                '-adba-9cc31afa87d0.jpg?1783911902'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/c/8c39dc54-611e-48a'
                '8-adba-9cc31afa87d0.jpg?1783911902'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/c/8c39dc54-611e-4'
                '8a8-adba-9cc31afa87d0.jpg?1783911902'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '0895c9b7-ae7d-4bb3-af17-3b75deb50a25',
        'name': 'Command Tower',
        'name_normalized': 'command tower',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': "{T}: Add one mana of any color in your commander's color identity.",
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 2,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/7/a73297d2-580c-4174'
                '-a427-265f6916d09f.jpg?1793021256'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/7/a73297d2-580c-417'
                '4-a427-265f6916d09f.jpg?1793021256'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/7/a73297d2-580c-4'
                '174-a427-265f6916d09f.jpg?1793021256'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '311a449d-dc74-46e6-9a47-6a597931f736',
        'name': 'Consecrated Sphinx',
        'name_normalized': 'consecrated sphinx',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{4}{U}{U}',
        'cmc': 6.0,
        'type_line': 'Creature — Sphinx',
        'oracle_text': (
            'Flying\nWhenever an opponent draws a card, you may draw two cards.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Flying'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 661,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/9/c9bd60fc-2777-44bc'
                '-b314-a792e8e48360.jpg?1797246756'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/9/c9bd60fc-2777-44b'
                'c-b314-a792e8e48360.jpg?1797246756'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/9/c9bd60fc-2777-4'
                '4bc-b314-a792e8e48360.jpg?1797246756'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'cc187110-1148-4090-bbb8-e205694a39f5',
        'name': 'Counterspell',
        'name_normalized': 'counterspell',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}{U}',
        'cmc': 2.0,
        'type_line': 'Instant',
        'oracle_text': 'Counter target spell.',
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 16,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/f/4f616706-ec97-4923'
                '-bb1e-11a69fbaa1f8.jpg?1783909630'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/f/4f616706-ec97-492'
                '3-bb1e-11a69fbaa1f8.jpg?1783909630'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/f/4f616706-ec97-4'
                '923-bb1e-11a69fbaa1f8.jpg?1783909630'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '6385fd0d-256d-4400-9319-afa8170024db',
        'name': 'Culling the Weak',
        'name_normalized': 'culling the weak',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{B}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            'As an additional cost to cast this spell, sacrifice a creatu'
            're.\nAdd {B}{B}{B}{B}.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 485,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/0/50c33f18-0a5c-4e46'
                '-ab0d-6e450915594f.jpg?1783946521'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/0/50c33f18-0a5c-4e4'
                '6-ab0d-6e450915594f.jpg?1783946521'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/0/50c33f18-0a5c-4'
                'e46-ab0d-6e450915594f.jpg?1783946521'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '8b755881-a72d-4e21-a369-d2924eb4585a',
        'name': 'Cultivate',
        'name_normalized': 'cultivate',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{G}',
        'cmc': 3.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'Search your library for up to two basic land cards, reveal t'
            'hose cards, put one onto the battlefield tapped and the othe'
            'r into your hand, then shuffle.'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 20,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/7/a78f5d3f-74d6-4ec1'
                '-89c4-e24639d3f4ba.jpg?1793281380'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/7/a78f5d3f-74d6-4ec'
                '1-89c4-e24639d3f4ba.jpg?1793281380'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/7/a78f5d3f-74d6-4'
                'ec1-89c4-e24639d3f4ba.jpg?1793281380'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'd75b9c82-1b49-4c3e-a1b5-aeef57d6644b',
        'name': 'Cyclonic Rift',
        'name_normalized': 'cyclonic rift',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Instant',
        'oracle_text': (
            "Return target nonland permanent you don't control to its own"
            "er's hand.\nOverload {6}{U} (You may cast this spell for its "
            'overload cost. If you do, change "target" in its text to "each.")'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Overload'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 59,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/d/f/dfb7c4b9-f2f4-4d4e'
                '-baf2-86551c8150fe.jpg?1783913339'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/d/f/dfb7c4b9-f2f4-4d4'
                'e-baf2-86551c8150fe.jpg?1783913339'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/d/f/dfb7c4b9-f2f4-4'
                'd4e-baf2-86551c8150fe.jpg?1783913339'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '53f7c868-b03e-4fc2-8dcf-a75bbfa3272b',
        'name': 'Dark Ritual',
        'name_normalized': 'dark ritual',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{B}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': 'Add {B}{B}{B}.',
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 34,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/1/11e12a84-e7be-4afc'
                '-a230-c2e644743fa8.jpg?1783903013'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/1/11e12a84-e7be-4af'
                'c-a230-c2e644743fa8.jpg?1783903013'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/1/11e12a84-e7be-4'
                'afc-a230-c2e644743fa8.jpg?1783903013'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': '0456ec64-2c81-4763-a352-8ff64a4c3d6b',
        'name': 'Deadly Rollick',
        'name_normalized': 'deadly rollick',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}{B}',
        'cmc': 4.0,
        'type_line': 'Instant',
        'oracle_text': (
            'If you control a commander, you may cast this spell without '
            'paying its mana cost.\nExile target creature.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 105,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/e/0e13f735-54fa-42b6'
                '-aea4-ced33811d7d4.jpg?1783915679'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/e/0e13f735-54fa-42b'
                '6-aea4-ced33811d7d4.jpg?1783915679'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/e/0e13f735-54fa-4'
                '2b6-aea4-ced33811d7d4.jpg?1783915679'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '4b8d82fe-571d-4fd6-8d0c-77b7e5ef3e23',
        'name': 'Deeproot Historian',
        'name_normalized': 'deeproot historian',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}{G}',
        'cmc': 4.0,
        'type_line': 'Creature — Merfolk Druid',
        'oracle_text': (
            'Merfolk and Druid cards in your graveyard have retrace. (You'
            ' may cast cards with retrace from your graveyard by discardi'
            'ng a land card in addition to paying their other costs.)'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 7632,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/f/fffb73ed-5748-4c2a'
                '-afe5-e29bf954b578.jpg?1783913907'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/f/fffb73ed-5748-4c2'
                'a-afe5-e29bf954b578.jpg?1783913907'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/f/fffb73ed-5748-4'
                'c2a-afe5-e29bf954b578.jpg?1783913907'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '188656d8-4ea8-4e58-88da-b010a16eb6f2',
        'name': 'Deeproot Pilgrimage',
        'name_normalized': 'deeproot pilgrimage',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'Whenever one or more nontoken Merfolk you control become tap'
            'ped, create a 1/1 blue Merfolk creature token with hexproof.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4553,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/e/2/e2449311-a705-4a31'
                '-a345-a36d436ae561.jpg?1783913797'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/e/2/e2449311-a705-4a3'
                '1-a345-a36d436ae561.jpg?1783913797'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/e/2/e2449311-a705-4'
                'a31-a345-a36d436ae561.jpg?1783913797'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '8e7b31eb-7a91-4992-b24a-d81173e1dbc8',
        'name': 'Deeproot Waters',
        'name_normalized': 'deeproot waters',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}',
        'cmc': 3.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'Whenever you cast a Merfolk spell, create a 1/1 blue Merfolk'
            ' creature token with hexproof. (A creature with hexproof can'
            "'t be the target of spells or abilities your opponents control.)"
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4466,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/6/a624ef59-69e6-4a41'
                '-b41a-3d19e287fe08.jpg?1783913888'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/6/a624ef59-69e6-4a4'
                '1-b41a-3d19e287fe08.jpg?1783913888'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/6/a624ef59-69e6-4'
                'a41-b41a-3d19e287fe08.jpg?1783913888'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'ae120613-97d6-4393-b39d-c3e6c076f5d6',
        'name': 'Deflecting Swat',
        'name_normalized': 'deflecting swat',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{R}',
        'cmc': 3.0,
        'type_line': 'Instant',
        'oracle_text': (
            'If you control a commander, you may cast this spell without '
            'paying its mana cost.\nYou may choose new targets for target spell or ability.'
        ),
        'colors': ['R'],
        'color_identity': ['R'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 74,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/4/b4b36435-55b3-4615'
                '-8812-af41d4fc64d9.jpg?1783915656'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/4/b4b36435-55b3-461'
                '5-8812-af41d4fc64d9.jpg?1783915656'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/4/b4b36435-55b3-4'
                '615-8812-af41d4fc64d9.jpg?1783915656'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '9a1412db-45ad-46ea-8f12-a85d203113d8',
        'name': 'Demonic Consultation',
        'name_normalized': 'demonic consultation',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{B}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Choose a card name. Exile the top six cards of your library,'
            ' then reveal cards from the top of your library until you re'
            'veal a card with the chosen name. Put that card into your ha'
            'nd and exile all other cards revealed this way.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 936,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/d/1d779f19-3068-4976'
                '-b96b-8f93d156900b.jpg?1797246704'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/d/1d779f19-3068-497'
                '6-b96b-8f93d156900b.jpg?1797246704'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/d/1d779f19-3068-4'
                '976-b96b-8f93d156900b.jpg?1797246704'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '82004860-e589-4e38-8d61-8c0210e4ea39',
        'name': 'Demonic Tutor',
        'name_normalized': 'demonic tutor',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{B}',
        'cmc': 2.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'Search your library for a card, put that card into your hand, then shuffle.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 67,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/2/a24b4cb6-cebb-428b'
                '-8654-74347a6a8d63.jpg?1783915679'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/2/a24b4cb6-cebb-428'
                'b-8654-74347a6a8d63.jpg?1783915679'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/2/a24b4cb6-cebb-4'
                '28b-8654-74347a6a8d63.jpg?1783915679'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'ac6c5852-71c7-4f19-8c87-ccb345052862',
        'name': 'Distant Melody',
        'name_normalized': 'distant melody',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}{U}',
        'cmc': 4.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'Choose a creature type. Draw a card for each permanent you control of that type.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 668,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/1/f1d7e8c9-0936-47eb'
                '-8996-309e7a7edcad.jpg?1783911526'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/1/f1d7e8c9-0936-47e'
                'b-8996-309e7a7edcad.jpg?1783911526'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/1/f1d7e8c9-0936-4'
                '7eb-8996-309e7a7edcad.jpg?1783911526'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'aadd10d0-6dd0-4bdc-8d93-ff08e29a5863',
        'name': 'Drannith Magistrate',
        'name_normalized': 'drannith magistrate',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{W}',
        'cmc': 2.0,
        'type_line': 'Creature — Human Wizard',
        'oracle_text': "Your opponents can't cast spells from anywhere other than their hands.",
        'colors': ['W'],
        'color_identity': ['W'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 786,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/8/98b0a4a8-9319-451b'
                '-9b79-b0bca7a41e91.jpg?1783931091'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/8/98b0a4a8-9319-451'
                'b-9b79-b0bca7a41e91.jpg?1783931091'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/8/98b0a4a8-9319-4'
                '51b-9b79-b0bca7a41e91.jpg?1783931091'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'dd8538e6-cd5f-4a88-aff5-eb5e76ce8ddb',
        'name': 'Dreamroot Cascade',
        'name_normalized': 'dreamroot cascade',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'This land enters tapped unless you control two or more other'
            ' lands.\n{T}: Add {G} or {U}.'
        ),
        'colors': [],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 171,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/e/f/ef662b92-5a7f-48c9'
                '-bcc1-14b55e091aef.jpg?1783903621'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/e/f/ef662b92-5a7f-48c'
                '9-bcc1-14b55e091aef.jpg?1783903621'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/e/f/ef662b92-5a7f-4'
                '8c9-bcc1-14b55e091aef.jpg?1783903621'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '6c901ff4-15c3-468f-9a1b-4c69a7bbc31a',
        'name': 'Emperor Mihail II',
        'name_normalized': 'emperor mihail ii',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}{U}',
        'cmc': 3.0,
        'type_line': 'Legendary Creature — Merfolk Noble',
        'oracle_text': (
            'You may look at the top card of your library any time.\nYou m'
            'ay cast Merfolk spells from the top of your library.\nWheneve'
            'r you cast a Merfolk spell, you may pay {1}. If you do, crea'
            'te a 1/1 blue Merfolk creature token.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4284,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/4/444ccd33-e88f-4d37'
                '-8a99-e10096eef5d3.jpg?1783913888'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/4/444ccd33-e88f-4d3'
                '7-8a99-e10096eef5d3.jpg?1783913888'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/4/444ccd33-e88f-4'
                'd37-8a99-e10096eef5d3.jpg?1783913888'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '4e7a8817-1a66-45c3-ade9-eac79b40b89f',
        'name': 'Emrakul, the Promised End',
        'name_normalized': 'emrakul, the promised end',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{13}',
        'cmc': 13.0,
        'type_line': 'Legendary Creature — Eldrazi',
        'oracle_text': (
            'This spell costs {1} less to cast for each card type among c'
            'ards in your graveyard.\nWhen you cast this spell, you gain c'
            "ontrol of target opponent during that player's next turn. Af"
            'ter that turn, that player takes an extra turn.\nFlying, tram'
            'ple, protection from instants'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': ['Flying', 'Protection', 'Trample'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1842,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/7/1/71911392-42b0-4b6d'
                '-baf7-918a4bd3b924.jpg?1783908188'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/7/1/71911392-42b0-4b6'
                'd-baf7-918a4bd3b924.jpg?1783908188'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/7/1/71911392-42b0-4'
                'b6d-baf7-918a4bd3b924.jpg?1783908188'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c5229c17-b7be-4b05-b683-f2277edc4849',
        'name': 'Enlightened Tutor',
        'name_normalized': 'enlightened tutor',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{W}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Search your library for an artifact or enchantment card, rev'
            'eal it, then shuffle and put that card on top.'
        ),
        'colors': ['W'],
        'color_identity': ['W'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 125,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/c/1c9675fb-1a89-420f'
                '-aea8-50e0642f549c.jpg?1783918516'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/c/1c9675fb-1a89-420'
                'f-aea8-50e0642f549c.jpg?1783918516'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/c/1c9675fb-1a89-4'
                '20f-aea8-50e0642f549c.jpg?1783918516'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '5def9f38-0a0b-4e8d-9f9d-29dcb46520b4',
        'name': 'Esper Sentinel',
        'name_normalized': 'esper sentinel',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{W}',
        'cmc': 1.0,
        'type_line': 'Artifact Creature — Human Soldier',
        'oracle_text': (
            'Whenever an opponent casts their first noncreature spell eac'
            'h turn, draw a card unless that player pays {X}, where X is '
            "this creature's power."
        ),
        'colors': ['W'],
        'color_identity': ['W'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 80,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/3/f3537373-ef54-4578'
                '-9d05-6216420ee349.jpg?1783926893'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/3/f3537373-ef54-457'
                '8-9d05-6216420ee349.jpg?1783926893'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/3/f3537373-ef54-4'
                '578-9d05-6216420ee349.jpg?1783926893'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'fdd94383-b573-439a-8e1c-925af887c5a6',
        'name': 'Evacuation',
        'name_normalized': 'evacuation',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}{U}{U}',
        'cmc': 5.0,
        'type_line': 'Instant',
        'oracle_text': "Return all creatures to their owners' hands.",
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1934,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/1/b11037bc-e719-461e'
                '-a89e-9c026dfd9fd4.jpg?1783913887'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/1/b11037bc-e719-461'
                'e-a89e-9c026dfd9fd4.jpg?1783913887'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/1/b11037bc-e719-4'
                '61e-a89e-9c026dfd9fd4.jpg?1783913887'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'b45fdeab-00cc-4422-af9f-66f30a880a7c',
        'name': 'Evolution Sage',
        'name_normalized': 'evolution sage',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{G}',
        'cmc': 3.0,
        'type_line': 'Creature — Elf Druid',
        'oracle_text': (
            'Landfall — Whenever a land you control enters, proliferate. '
            '(Choose any number of permanents and/or players, then give e'
            'ach another counter of each kind already there.)'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': ['Proliferate', 'Landfall'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 403,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/d/1d58d08d-cd62-416d'
                '-8d8e-7d9c56d5c4da.jpg?1783904546'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/d/1d58d08d-cd62-416'
                'd-8d8e-7d9c56d5c4da.jpg?1783904546'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/d/1d58d08d-cd62-4'
                '16d-8d8e-7d9c56d5c4da.jpg?1783904546'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '27b047e3-0d41-45e2-98e9-9391d7923a1e',
        'name': 'Exotic Orchard',
        'name_normalized': 'exotic orchard',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}: Add one mana of any color that a land an opponent controls could produce.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 9,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/a/0a4a51a3-fb8b-4611'
                '-8f94-fbcab547423c.jpg?1793021293'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/a/0a4a51a3-fb8b-461'
                '1-8f94-fbcab547423c.jpg?1793021293'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/a/0a4a51a3-fb8b-4'
                '611-8f94-fbcab547423c.jpg?1793021293'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'b8f566ea-8283-4afa-9ac8-737e26419283',
        'name': 'Explore',
        'name_normalized': 'explore',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{G}',
        'cmc': 2.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'You may play an additional land this turn.\nDraw a card.'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 242,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/b/ab9dbf0b-2c1d-463c'
                '-b675-ff711c282e56.jpg?1783904770'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/b/ab9dbf0b-2c1d-463'
                'c-b675-ff711c282e56.jpg?1783904770'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/b/ab9dbf0b-2c1d-4'
                '63c-b675-ff711c282e56.jpg?1783904770'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '0c25f6b1-8fb3-4406-9605-0282d2dbbcec',
        'name': 'Faerie Conclave',
        'name_normalized': 'faerie conclave',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'This land enters tapped.\n{T}: Add {U}.\n{1}{U}: This land bec'
            'omes a 2/1 blue Faerie creature with flying until end of tur'
            "n. It's still a land."
        ),
        'colors': [],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 5175,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/f/8f4ab639-b439-462e'
                '-acc3-69b5d6bb29da.jpg?1783936205'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/f/8f4ab639-b439-462'
                'e-acc3-69b5d6bb29da.jpg?1783936205'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/f/8f4ab639-b439-4'
                '62e-acc3-69b5d6bb29da.jpg?1783936205'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'a984db23-40ea-428d-829f-e944267280f8',
        'name': 'Faerie Mastermind',
        'name_normalized': 'faerie mastermind',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Creature — Faerie Rogue',
        'oracle_text': (
            'Flash\nFlying\nWhenever an opponent draws their second card ea'
            'ch turn, you draw a card.\n{3}{U}: Each player draws a card.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Flying', 'Flash'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 282,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/c/bc9a7599-3c7d-4b83'
                '-bff3-e3d1f20f1b0f.jpg?1783903820'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/c/bc9a7599-3c7d-4b8'
                '3-bff3-e3d1f20f1b0f.jpg?1783903820'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/c/bc9a7599-3c7d-4'
                'b83-bff3-e3d1f20f1b0f.jpg?1783903820'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '95560508-7ac9-4be9-8a3f-3c7d5b52807b',
        'name': 'Fellwar Stone',
        'name_normalized': 'fellwar stone',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact',
        'oracle_text': (
            '{T}: Add one mana of any color that a land an opponent controls could produce.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 17,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/3/e/3ef87948-0ad9-4757'
                '-a692-2262c8e24367.jpg?1785759354'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/3/e/3ef87948-0ad9-475'
                '7-a692-2262c8e24367.jpg?1785759354'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/3/e/3ef87948-0ad9-4'
                '757-a692-2262c8e24367.jpg?1785759354'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'd09c9cba-fdd2-479b-ad5d-d05181c3e3f9',
        'name': 'Fierce Guardianship',
        'name_normalized': 'fierce guardianship',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}',
        'cmc': 3.0,
        'type_line': 'Instant',
        'oracle_text': (
            'If you control a commander, you may cast this spell without '
            'paying its mana cost.\nCounter target noncreature spell.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 84,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/7/f7f3dd95-bd14-4e0f'
                '-a388-444f9cf1b0dc.jpg?1783915698'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/7/f7f3dd95-bd14-4e0'
                'f-a388-444f9cf1b0dc.jpg?1783915698'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/7/f7f3dd95-bd14-4'
                'e0f-a388-444f9cf1b0dc.jpg?1783915698'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'dc974eb4-72b9-4213-887b-8ee684b93420',
        'name': 'Flooded Grove',
        'name_normalized': 'flooded grove',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}: Add {C}.\n{G/U}, {T}: Add {G}{G}, {G}{U}, or {U}{U}.'
        ),
        'colors': [],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 307,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/d/f/df797e0d-8ae2-4fdb'
                '-a33d-4ba7852b0172.jpg?1783903731'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/d/f/df797e0d-8ae2-4fd'
                'b-a33d-4ba7852b0172.jpg?1783903731'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/d/f/df797e0d-8ae2-4'
                'fdb-a33d-4ba7852b0172.jpg?1783903731'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'f3c7af78-a77d-4134-82a2-a5ce84285a84',
        'name': 'Flooded Strand',
        'name_normalized': 'flooded strand',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}, Pay 1 life, Sacrifice this land: Search your library fo'
            'r a Plains or Island card, put it onto the battlefield, then shuffle.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 38,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/f/8f85e12c-196b-4459'
                '-b81f-0c9c854e9f57.jpg?1783911240'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/f/8f85e12c-196b-445'
                '9-b81f-0c9c854e9f57.jpg?1783911240'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/f/8f85e12c-196b-4'
                '459-b81f-0c9c854e9f57.jpg?1783911240'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '86bf58f2-7f25-4e10-b797-25e0e8e67769',
        'name': 'Flusterstorm',
        'name_normalized': 'flusterstorm',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Counter target instant or sorcery spell unless its controlle'
            'r pays {1}.\nStorm (When you cast this spell, copy it for eac'
            'h spell cast before it this turn. You may choose new targets for the copies.)'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Storm'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 308,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/9/f900eeb7-7c45-44bc'
                '-ad3a-0bbe594ecf50.jpg?1783935548'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/9/f900eeb7-7c45-44b'
                'c-ad3a-0bbe594ecf50.jpg?1783935548'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/9/f900eeb7-7c45-4'
                '4bc-ad3a-0bbe594ecf50.jpg?1783935548'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'ac2173f9-f223-440a-9231-fd98762bdc6f',
        'name': 'Force of Negation',
        'name_normalized': 'force of negation',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}{U}',
        'cmc': 3.0,
        'type_line': 'Instant',
        'oracle_text': (
            "If it's not your turn, you may exile a blue card from your h"
            "and rather than pay this spell's mana cost.\nCounter target n"
            'oncreature spell. If that spell is countered this way, exile'
            " it instead of putting it into its owner's graveyard."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 274,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/8/1825a719-1b2a-4af9'
                '-9cd2-7cb497cd0317.jpg?1783921916'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/8/1825a719-1b2a-4af'
                '9-9cd2-7cb497cd0317.jpg?1783921916'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/8/1825a719-1b2a-4'
                'af9-9cd2-7cb497cd0317.jpg?1783921916'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '956381ba-6d37-4a8a-846c-bad79222dbee',
        'name': 'Force of Will',
        'name_normalized': 'force of will',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}{U}{U}',
        'cmc': 5.0,
        'type_line': 'Instant',
        'oracle_text': (
            'You may pay 1 life and exile a blue card from your hand rath'
            "er than pay this spell's mana cost.\nCounter target spell."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 204,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/9/89f612d6-7c59-4a7b'
                '-a87d-45f789e88ba5.jpg?1789015964'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/9/89f612d6-7c59-4a7'
                'b-a87d-45f789e88ba5.jpg?1789015964'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/9/89f612d6-7c59-4'
                'a7b-a87d-45f789e88ba5.jpg?1789015964'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'b34bb2dc-c1af-4d77-b0b3-a0fb342a5fc6',
        'name': 'Forest',
        'name_normalized': 'forest',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Basic Land — Forest',
        'oracle_text': '({T}: Add {G}.)',
        'colors': [],
        'color_identity': ['G'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': None,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/2/e/2e781bfd-f8cb-4d20'
                '-b977-4359f3a21311.jpg?1791578317'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/2/e/2e781bfd-f8cb-4d2'
                '0-b977-4359f3a21311.jpg?1791578317'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/2/e/2e781bfd-f8cb-4'
                'd20-b977-4359f3a21311.jpg?1791578317'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '94e8b0a9-44a1-4dce-8d44-78681ae638a1',
        'name': 'Fountainport',
        'name_normalized': 'fountainport',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}: Add {C}.\n{2}, {T}, Sacrifice a token: Draw a card.\n{3},'
            ' {T}, Pay 1 life: Create a 1/1 blue Fish creature token.\n{4}'
            ', {T}: Create a Treasure token.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': ['Treasure'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 953,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/5/658cfcb7-81b7-48c6'
                '-9dd2-1663d06108cf.jpg?1783910785'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/5/658cfcb7-81b7-48c'
                '6-9dd2-1663d06108cf.jpg?1783910785'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/5/658cfcb7-81b7-4'
                '8c6-9dd2-1663d06108cf.jpg?1783910785'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'a54f0869-94c8-42af-9080-166efb9486a4',
        'name': 'Gamble',
        'name_normalized': 'gamble',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{R}',
        'cmc': 1.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'Search your library for a card, put that card into your hand'
            ', discard a card at random, then shuffle.'
        ),
        'colors': ['R'],
        'color_identity': ['R'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 244,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/e/8e37fae5-ddd0-4e16'
                '-8581-71579f89d9c5.jpg?1783918462'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/e/8e37fae5-ddd0-4e1'
                '6-8581-71579f89d9c5.jpg?1783918462'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/e/8e37fae5-ddd0-4'
                'e16-8581-71579f89d9c5.jpg?1783918462'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c0adbddc-b070-4c5f-afe0-0474c72a9251',
        'name': 'Gemstone Caverns',
        'name_normalized': 'gemstone caverns',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Legendary Land',
        'oracle_text': (
            "If this card is in your opening hand and you're not the star"
            'ting player, you may begin the game with Gemstone Caverns on'
            ' the battlefield with a luck counter on it. If you do, exile'
            ' a card from your hand.\n{T}: Add {C}. If Gemstone Caverns ha'
            's a luck counter on it, instead add one mana of any color.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 178,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/7/f/7f273641-c5f3-48bc'
                '-b89e-3cff52d26a0b.jpg?1797246648'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/7/f/7f273641-c5f3-48b'
                'c-b89e-3cff52d26a0b.jpg?1797246648'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/7/f/7f273641-c5f3-4'
                '8bc-b89e-3cff52d26a0b.jpg?1797246648'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': '9a02a9a7-39d9-4763-85d3-747a0540b60b',
        'name': 'Gilded Lotus',
        'name_normalized': 'gilded lotus',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{5}',
        'cmc': 5.0,
        'type_line': 'Artifact',
        'oracle_text': '{T}: Add three mana of any one color.',
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 420,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/2/8/28e619e6-ecc1-49c3'
                '-8fa9-ce42becdb9ba.jpg?1783903220'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/2/8/28e619e6-ecc1-49c'
                '3-8fa9-ce42becdb9ba.jpg?1783903220'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/2/8/28e619e6-ecc1-4'
                '9c3-8fa9-ce42becdb9ba.jpg?1783903220'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '1d67f5ff-1fce-45e5-b6a1-416c569351e2',
        'name': 'Gitaxian Probe',
        'name_normalized': 'gitaxian probe',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U/P}',
        'cmc': 1.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            '({U/P} can be paid with either {U} or 2 life.)\nLook at targe'
            "t player's hand.\nDraw a card."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 534,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/9/995486ce-58bb-4753'
                '-a812-0ca73ef1a235.jpg?1783941320'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/9/995486ce-58bb-475'
                '3-a812-0ca73ef1a235.jpg?1783941320'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/9/995486ce-58bb-4'
                '753-a812-0ca73ef1a235.jpg?1783941320'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c178953c-3888-4edd-9d0c-265bd82b1d24',
        'name': 'Glasspool Mimic // Glasspool Shore',
        'name_normalized': 'glasspool mimic // glasspool shore',
        'front_face_name': 'Glasspool Mimic',
        'layout': 'modal_dfc',
        'mana_cost': '{2}{U}',
        'cmc': 3.0,
        'type_line': 'Creature — Shapeshifter Rogue // Land',
        'oracle_text': (
            'You may have this creature enter as a copy of a creature you'
            " control, except it's a Shapeshifter Rogue in addition to it"
            's other types.\n//\nThis land enters tapped.\n{T}: Add {U}.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1160,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/a/5adcb500-8c77-4925'
                '-8e2c-1243502827d1.jpg?1783929404'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/a/5adcb500-8c77-492'
                '5-8e2c-1243502827d1.jpg?1783929404'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/a/5adcb500-8c77-4'
                '925-8e2c-1243502827d1.jpg?1783929404'
            ),
        },
        'card_faces': [
            {
                'name': 'Glasspool Mimic',
                'mana_cost': '{2}{U}',
                'type_line': 'Creature — Shapeshifter Rogue',
                'oracle_text': (
                    'You may have this creature enter as a copy of a creature you'
                    " control, except it's a Shapeshifter Rogue in addition to it"
                    's other types.'
                ),
                'image_uris': {
                    'small': (
                        'https://cards.scryfall.io/small/front/5/a/5adcb500-8c77-4925'
                        '-8e2c-1243502827d1.jpg?1783929404'
                    ),
                    'normal': (
                        'https://cards.scryfall.io/normal/front/5/a/5adcb500-8c77-492'
                        '5-8e2c-1243502827d1.jpg?1783929404'
                    ),
                    'art_crop': (
                        'https://cards.scryfall.io/art_crop/front/5/a/5adcb500-8c77-4'
                        '925-8e2c-1243502827d1.jpg?1783929404'
                    ),
                },
            },
            {
                'name': 'Glasspool Shore',
                'mana_cost': None,
                'type_line': 'Land',
                'oracle_text': (
                    'This land enters tapped.\n{T}: Add {U}.'
                ),
                'image_uris': {
                    'small': (
                        'https://cards.scryfall.io/small/back/5/a/5adcb500-8c77-4925-'
                        '8e2c-1243502827d1.jpg?1783929404'
                    ),
                    'normal': (
                        'https://cards.scryfall.io/normal/back/5/a/5adcb500-8c77-4925'
                        '-8e2c-1243502827d1.jpg?1783929404'
                    ),
                    'art_crop': (
                        'https://cards.scryfall.io/art_crop/back/5/a/5adcb500-8c77-49'
                        '25-8e2c-1243502827d1.jpg?1783929404'
                    ),
                },
            },
        ],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c749f23c-40c0-4159-b84c-a70cbb062c14',
        'name': 'Grand Abolisher',
        'name_normalized': 'grand abolisher',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{W}{W}',
        'cmc': 2.0,
        'type_line': 'Creature — Human Cleric',
        'oracle_text': (
            "During your turn, your opponents can't cast spells or activa"
            'te abilities of artifacts, creatures, or enchantments.'
        ),
        'colors': ['W'],
        'color_identity': ['W'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 256,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/e/e/ee793ed2-7d59-4640'
                '-8868-ad486600df2c.jpg?1783912003'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/e/e/ee793ed2-7d59-464'
                '0-8868-ad486600df2c.jpg?1783912003'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/e/e/ee793ed2-7d59-4'
                '640-8868-ad486600df2c.jpg?1783912003'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '34bcc217-dd91-45a0-90d7-a94d02f1f317',
        'name': 'Growth Spiral',
        'name_normalized': 'growth spiral',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{G}{U}',
        'cmc': 2.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Draw a card. You may put a land card from your hand onto the battlefield.'
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 247,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/e/4e518ba7-371d-4996'
                '-bebb-9f618e02db63.jpg?1793281444'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/e/4e518ba7-371d-499'
                '6-bebb-9f618e02db63.jpg?1793281444'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/e/4e518ba7-371d-4'
                '996-bebb-9f618e02db63.jpg?1793281444'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '687e772a-cdfe-41fd-a066-6cb3aee04193',
        'name': 'Hakbal of the Surging Soul',
        'name_normalized': 'hakbal of the surging soul',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{G}{U}',
        'cmc': 4.0,
        'type_line': 'Legendary Creature — Merfolk Scout',
        'oracle_text': (
            'At the beginning of combat on your turn, each Merfolk creatu'
            're you control explores. (Reveal the top card of your librar'
            "y. Put that card into your hand if it's a land. Otherwise, p"
            'ut a +1/+1 counter on the exploring creature, then put the c'
            'ard back or put it into your graveyard.)\nWhenever Hakbal att'
            'acks, you may put a land card from your hand onto the battle'
            "field. If you don't, draw a card."
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': ['Explore'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4020,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/e/7/e738e675-4fd1-4bc3'
                '-97f5-71d0e2fc3f2e.jpg?1783913937'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/e/7/e738e675-4fd1-4bc'
                '3-97f5-71d0e2fc3f2e.jpg?1783913937'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/e/7/e738e675-4fd1-4'
                'bc3-97f5-71d0e2fc3f2e.jpg?1783913937'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '42d121a2-5266-483a-ab16-e0a8073cd6a3',
        'name': 'Halimar Depths',
        'name_normalized': 'halimar depths',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'This land enters tapped.\nWhen this land enters, look at the '
            'top three cards of your library, then put them back in any order.\n{T}: Add {U}.'
        ),
        'colors': [],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1393,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/3/63eb18e0-c723-4de4'
                '-8498-c5362c75b2b4.jpg?1783909574'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/3/63eb18e0-c723-4de'
                '4-8498-c5362c75b2b4.jpg?1783909574'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/3/63eb18e0-c723-4'
                'de4-8498-c5362c75b2b4.jpg?1783909574'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'f1750962-a87c-49f6-b731-02ae971ac6ea',
        'name': 'Hallowed Fountain',
        'name_normalized': 'hallowed fountain',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land — Plains Island',
        'oracle_text': (
            '({T}: Add {W} or {U}.)\nAs this land enters, you may pay 2 li'
            "fe. If you don't, it enters tapped."
        ),
        'colors': [],
        'color_identity': ['U', 'W'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 57,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/7/b7285986-7e08-4969'
                '-86ef-452dc5bfdd9f.jpg?1784036830'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/7/b7285986-7e08-496'
                '9-86ef-452dc5bfdd9f.jpg?1784036830'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/7/b7285986-7e08-4'
                '969-86ef-452dc5bfdd9f.jpg?1784036830'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'a1f3da21-af6d-450e-bf0b-985d158418e6',
        'name': 'Hardened Scales',
        'name_normalized': 'hardened scales',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{G}',
        'cmc': 1.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'If one or more +1/+1 counters would be put on a creature you'
            ' control, that many plus one +1/+1 counters are put on it instead.'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 188,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/9/99cfd1a8-49fd-4cc0'
                '-96f2-f9f159ce5d55.jpg?1783903765'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/9/99cfd1a8-49fd-4cc'
                '0-96f2-f9f159ce5d55.jpg?1783903765'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/9/99cfd1a8-49fd-4'
                'cc0-96f2-f9f159ce5d55.jpg?1783903765'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '366a218e-84d3-4cf9-bbc8-f2f8ecce92a3',
        'name': 'Herald of Secret Streams',
        'name_normalized': 'herald of secret streams',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}{U}',
        'cmc': 4.0,
        'type_line': 'Creature — Merfolk Warrior',
        'oracle_text': "Creatures you control with +1/+1 counters on them can't be blocked.",
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1044,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/e/6/e6e1f2ab-e437-444e'
                '-9edb-73278d9c7616.jpg?1783913886'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/e/6/e6e1f2ab-e437-444'
                'e-9edb-73278d9c7616.jpg?1783913886'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/e/6/e6e1f2ab-e437-4'
                '44e-9edb-73278d9c7616.jpg?1783913886'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c02c5547-b9c9-4b2d-9d12-e87bfba8f2d2',
        'name': "Herald's Horn",
        'name_normalized': "herald's horn",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}',
        'cmc': 3.0,
        'type_line': 'Artifact',
        'oracle_text': (
            'As this artifact enters, choose a creature type.\nCreature sp'
            'ells you cast of the chosen type cost {1} less to cast.\nAt t'
            'he beginning of your upkeep, look at the top card of your li'
            "brary. If it's a creature card of the chosen type, you may r"
            'eveal it and put it into your hand.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 157,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/e/8/e8fcf84c-0c2e-42c4'
                '-b860-622227e3cde3.jpg?1793197563'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/e/8/e8fcf84c-0c2e-42c'
                '4-b860-622227e3cde3.jpg?1793197563'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/e/8/e8fcf84c-0c2e-4'
                '2c4-b860-622227e3cde3.jpg?1793197563'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'fb5a3403-7f0b-406c-8c4f-d693be010ca6',
        'name': 'Hinterland Harbor',
        'name_normalized': 'hinterland harbor',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'This land enters tapped unless you control a Forest or an Is'
            'land.\n{T}: Add {G} or {U}.'
        ),
        'colors': [],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 98,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/e/be99af65-ca51-48f4'
                '-a004-baf21e267cc8.jpg?1793281457'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/e/be99af65-ca51-48f'
                '4-a004-baf21e267cc8.jpg?1793281457'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/e/be99af65-ca51-4'
                '8f4-a004-baf21e267cc8.jpg?1793281457'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'd4a84e78-d9b9-4c67-8a4b-4329e65f0f15',
        'name': 'Hullbreaker Horror',
        'name_normalized': 'hullbreaker horror',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{5}{U}{U}',
        'cmc': 7.0,
        'type_line': 'Creature — Kraken Horror',
        'oracle_text': (
            "Flash\nThis spell can't be countered.\nWhenever you cast a spe"
            "ll, choose up to one —\n• Return target spell you don't contr"
            "ol to its owner's hand.\n• Return target nonland permanent to its owner's hand."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Flash'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 278,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/3/137acb70-a1fd-4ea9'
                '-a5d9-f4b438eb5e82.jpg?1783908162'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/3/137acb70-a1fd-4ea'
                '9-a5d9-f4b438eb5e82.jpg?1783908162'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/3/137acb70-a1fd-4'
                'ea9-a5d9-f4b438eb5e82.jpg?1783908162'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '16cd0b90-f70c-4efa-b252-8de8784ef9a3',
        'name': 'Imperial Seal',
        'name_normalized': 'imperial seal',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{B}',
        'cmc': 1.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'Search your library for a card, then shuffle and put that ca'
            'rd on top. You lose 2 life.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 549,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/e/7/e71a6bd3-7478-4c3a'
                '-8ae0-98352ce28492.jpg?1783921904'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/e/7/e71a6bd3-7478-4c3'
                'a-8ae0-98352ce28492.jpg?1783921904'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/e/7/e71a6bd3-7478-4'
                'c3a-8ae0-98352ce28492.jpg?1783921904'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '675281ff-b81f-4e5e-9f85-9f8cd202b50b',
        'name': 'Inkmoth Nexus',
        'name_normalized': 'inkmoth nexus',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}: Add {C}.\n{1}: This land becomes a 1/1 Phyrexian Blinkmo'
            'th artifact creature with flying and infect until end of tur'
            "n. It's still a land. (It deals damage to creatures in the f"
            'orm of -1/-1 counters and to players in the form of poison counters.)'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1951,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/e/c/ec50c1c3-885e-47d3'
                '-ada7-cc0edbf09df1.jpg?1783941359'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/e/c/ec50c1c3-885e-47d'
                '3-ada7-cc0edbf09df1.jpg?1783941359'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/e/c/ec50c1c3-885e-4'
                '7d3-ada7-cc0edbf09df1.jpg?1783941359'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '9b9a10ff-5a5d-4df8-88aa-18d84ff9117c',
        'name': 'Inspiring Call',
        'name_normalized': 'inspiring call',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{G}',
        'cmc': 3.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Draw a card for each creature you control with a +1/+1 count'
            'er on it. Those creatures gain indestructible until end of t'
            'urn. (Damage and effects that say "destroy" don\'t destroy them.)'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 283,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/2/5/2555ec7b-5cc2-4ffd'
                '-9344-6368019feff9.jpg?1783904804'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/2/5/2555ec7b-5cc2-4ff'
                'd-9344-6368019feff9.jpg?1783904804'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/2/5/2555ec7b-5cc2-4'
                'ffd-9344-6368019feff9.jpg?1783904804'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '3c9faba7-f2d3-4978-be94-020dc8003dc0',
        'name': 'Intuition',
        'name_normalized': 'intuition',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}',
        'cmc': 3.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Search your library for three cards and reveal them. Target '
            'opponent chooses one. Put that card into your hand and the r'
            'est into your graveyard. Then shuffle.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 2033,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/1/b13e73a5-067d-4dbd'
                '-9c98-34a0db6140de.jpg?1783938497'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/1/b13e73a5-067d-4db'
                'd-9c98-34a0db6140de.jpg?1783938497'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/1/b13e73a5-067d-4'
                'dbd-9c98-34a0db6140de.jpg?1783938497'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'b2c6aa39-2d2a-459c-a555-fb48ba993373',
        'name': 'Island',
        'name_normalized': 'island',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Basic Land — Island',
        'oracle_text': '({T}: Add {U}.)',
        'colors': [],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': None,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/3/1335d293-3dd2-4f13'
                '-bd2c-22181f4528ee.jpg?1791578424'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/3/1335d293-3dd2-4f1'
                '3-bd2c-22181f4528ee.jpg?1791578424'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/3/1335d293-3dd2-4'
                'f13-bd2c-22181f4528ee.jpg?1791578424'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '3321c134-bf5b-4f63-8035-fca0bbdfa86b',
        'name': 'Jace, Multiverse Architect',
        'name_normalized': 'jace, multiverse architect',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{W}{U}{B}{R}',
        'cmc': 5.0,
        'type_line': 'Legendary Planeswalker — Jace',
        'oracle_text': (
            "At the beginning of combat on each opponent's turn, they may"
            " pay {2}. If they don't, creatures they control can't attack"
            ' Jaces you control this turn.\n+1: Draw two cards, then put a'
            ' card from your hand on the bottom of your library.\n−3: Exil'
            'e another target planeswalker or creature you control. Revea'
            'l cards from the top of your library until you reveal a crea'
            'ture or planeswalker card. Put that card onto the battlefiel'
            'd and the rest on the bottom of your library in a random ord'
            'er.\nJace, Multiverse Architect can be your commander.'
        ),
        'colors': ['B', 'R', 'U', 'W'],
        'color_identity': ['B', 'R', 'U', 'W'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 6118,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/5/55cd03d9-2535-4cf3'
                '-a8b2-1418e1190f4a.jpg?1789644316'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/5/55cd03d9-2535-4cf'
                '3-a8b2-1418e1190f4a.jpg?1789644316'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/5/55cd03d9-2535-4'
                'cf3-a8b2-1418e1190f4a.jpg?1789644316'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '7f77a84e-5a4b-4834-aefa-3cecc175ae8e',
        'name': 'Jace, the Mind Sculptor',
        'name_normalized': 'jace, the mind sculptor',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}{U}',
        'cmc': 4.0,
        'type_line': 'Legendary Planeswalker — Jace',
        'oracle_text': (
            "+2: Look at the top card of target player's library. You may"
            " put that card on the bottom of that player's library.\n0: Dr"
            'aw three cards, then put two cards from your hand on top of '
            'your library in any order.\n−1: Return target creature to its'
            " owner's hand.\n−12: Exile all cards from target player's lib"
            'rary, then that player shuffles their hand into their library.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 3212,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/8/c8817585-0d32-4d56'
                '-9142-0d29512e86a9.jpg?1783930196'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/8/c8817585-0d32-4d5'
                '6-9142-0d29512e86a9.jpg?1783930196'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/8/c8817585-0d32-4'
                'd56-9142-0d29512e86a9.jpg?1783930196'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '0b5d174c-7d4d-4c31-a582-8169d3bc932a',
        'name': 'Jadelight Ranger',
        'name_normalized': 'jadelight ranger',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{G}{G}',
        'cmc': 3.0,
        'type_line': 'Creature — Merfolk Scout Ranger',
        'oracle_text': (
            'When this creature enters, it explores, then it explores aga'
            'in. (Reveal the top card of your library. Put that card into'
            " your hand if it's a land. Otherwise, put a +1/+1 counter on"
            ' this creature, then put the card back or put it into your g'
            'raveyard. Then repeat this process.)'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': ['Explore'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 14027,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/d/bd117880-4e5d-4dd4'
                '-9719-6d6f5ecca91f.jpg?1783908636'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/d/bd117880-4e5d-4dd'
                '4-9719-6d6f5ecca91f.jpg?1783908636'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/d/bd117880-4e5d-4'
                'dd4-9719-6d6f5ecca91f.jpg?1783908636'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '0a72d6cd-b4a7-4c42-90ba-a14f1733d00e',
        'name': 'Jadelight Spelunker',
        'name_normalized': 'jadelight spelunker',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{X}{G}',
        'cmc': 1.0,
        'type_line': 'Creature — Merfolk Scout',
        'oracle_text': (
            'When this creature enters, it explores X times. (To have it '
            'explore, reveal the top card of your library. Put that card '
            "into your hand if it's a land. Otherwise, put a +1/+1 counte"
            'r on that creature, then put the card back or put it into your graveyard.)'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': ['Explore'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 9816,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/8/68e633d3-47e2-48c5'
                '-9be3-574ce5023bf7.jpg?1783913744'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/8/68e633d3-47e2-48c'
                '5-9be3-574ce5023bf7.jpg?1783913744'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/8/68e633d3-47e2-4'
                '8c5-9be3-574ce5023bf7.jpg?1783913744'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '0fd114c4-092b-4e28-b0dc-ef529f3bc73e',
        'name': "Jeska's Will",
        'name_normalized': "jeska's will",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{R}',
        'cmc': 3.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'Choose one. If you control a commander as you cast this spel'
            'l, you may choose both instead.\n• Add {R} for each card in t'
            "arget opponent's hand.\n• Exile the top three cards of your l"
            'ibrary. You may play them this turn.'
        ),
        'colors': ['R'],
        'color_identity': ['R'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 108,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/9/99e0c371-1024-4432'
                '-9fd9-3bc29c8d38e4.jpg?1797249574'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/9/99e0c371-1024-443'
                '2-9fd9-3bc29c8d38e4.jpg?1797249574'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/9/99e0c371-1024-4'
                '432-9fd9-3bc29c8d38e4.jpg?1797249574'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': 'eb23aed0-c450-4e57-96f2-2866dceca004',
        'name': 'Jin-Gitaxias, Core Augur',
        'name_normalized': 'jin-gitaxias, core augur',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{8}{U}{U}',
        'cmc': 10.0,
        'type_line': 'Legendary Creature — Phyrexian Praetor',
        'oracle_text': (
            'Flash\nAt the beginning of your end step, draw seven cards.\nE'
            "ach opponent's maximum hand size is reduced by seven."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Flash'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1709,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/4/14a360b6-c7b4-4b25'
                '-8288-b3bb8d527bda.jpg?1783935545'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/4/14a360b6-c7b4-4b2'
                '5-8288-b3bb8d527bda.jpg?1783935545'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/4/14a360b6-c7b4-4'
                'b25-8288-b3bb8d527bda.jpg?1783935545'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'f5daadc1-98ff-480a-82bb-fe7bfaa7b60e',
        'name': 'Jin-Gitaxias, Progress Tyrant',
        'name_normalized': 'jin-gitaxias, progress tyrant',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{5}{U}{U}',
        'cmc': 7.0,
        'type_line': 'Legendary Creature — Phyrexian Praetor',
        'oracle_text': (
            'Whenever you cast an artifact, instant, or sorcery spell, co'
            'py that spell. You may choose new targets for the copy. This'
            ' ability triggers only once each turn. (A copy of a permanen'
            't spell becomes a token.)\nWhenever an opponent casts an arti'
            'fact, instant, or sorcery spell, counter that spell. This ab'
            'ility triggers only once each turn.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1760,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/5/c57b4876-5387-4f73'
                '-b8e2-8e7bdca8b0bc.jpg?1783923901'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/5/c57b4876-5387-4f7'
                '3-b8e2-8e7bdca8b0bc.jpg?1783923901'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/5/c57b4876-5387-4'
                'f73-b8e2-8e7bdca8b0bc.jpg?1783923901'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '0ca233f4-1b7f-4807-ab6e-2b1f5439b3db',
        'name': 'Karn Liberated',
        'name_normalized': 'karn liberated',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{7}',
        'cmc': 7.0,
        'type_line': 'Legendary Planeswalker — Karn',
        'oracle_text': (
            '+4: Target player exiles a card from their hand.\n−3: Exile t'
            'arget permanent.\n−14: Restart the game, leaving in exile all'
            ' non-Aura permanent cards exiled with Karn. Then put those c'
            'ards onto the battlefield under your control.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 7205,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/b/4b0c6662-4dde-40a2'
                '-97e0-0318478c0367.jpg?1783930222'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/b/4b0c6662-4dde-40a'
                '2-97e0-0318478c0367.jpg?1783930222'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/b/4b0c6662-4dde-4'
                '0a2-97e0-0318478c0367.jpg?1783930222'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '9fb8cd81-403a-4988-8f1c-b8eccf8abd9c',
        'name': "Karn's Bastion",
        'name_normalized': "karn's bastion",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}: Add {C}.\n{4}, {T}: Proliferate. (Choose any number of p'
            'ermanents and/or players, then give each another counter of '
            'each kind already there.)'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': ['Proliferate'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 209,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/2/2/22017ec2-3552-4865'
                '-af76-dba042b141f5.jpg?1783906011'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/2/2/22017ec2-3552-486'
                '5-af76-dba042b141f5.jpg?1783906011'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/2/2/22017ec2-3552-4'
                '865-af76-dba042b141f5.jpg?1783906011'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '005ee549-1bf5-478f-bc3f-3e791bd7eecf',
        'name': 'Kindred Discovery',
        'name_normalized': 'kindred discovery',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}{U}{U}',
        'cmc': 5.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'As this enchantment enters, choose a creature type.\nWhenever'
            ' a creature you control of the chosen type enters or attacks, draw a card.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 338,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/9/19bdedb2-768b-4adf'
                '-8193-917a10c8f729.jpg?1783903239'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/9/19bdedb2-768b-4ad'
                'f-8193-917a10c8f729.jpg?1783903239'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/9/19bdedb2-768b-4'
                'adf-8193-917a10c8f729.jpg?1783903239'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '22c044ad-77d7-4c93-953d-e2daa9686ff7',
        'name': "Kiora's Follower",
        'name_normalized': "kiora's follower",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{G}{U}',
        'cmc': 2.0,
        'type_line': 'Creature — Merfolk',
        'oracle_text': '{T}: Untap another target permanent.',
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1634,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/3/6/3666d3eb-fc62-4966'
                '-9149-aa3435650c29.jpg?1783913849'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/3/6/3666d3eb-fc62-496'
                '6-9149-aa3435650c29.jpg?1783913849'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/3/6/3666d3eb-fc62-4'
                '966-9149-aa3435650c29.jpg?1783913849'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '1efe485e-6874-4f4c-b981-e10f41670865',
        'name': 'Kiora, Behemoth Beckoner',
        'name_normalized': 'kiora, behemoth beckoner',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{G/U}',
        'cmc': 3.0,
        'type_line': 'Legendary Planeswalker — Kiora',
        'oracle_text': (
            'Whenever a creature you control with power 4 or greater ente'
            'rs, draw a card.\n−1: Untap target permanent.'
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 2412,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/7/a/7a61b1a6-a75f-47b0'
                '-b215-de9708b6d773.jpg?1783933378'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/7/a/7a61b1a6-a75f-47b'
                '0-b215-de9708b6d773.jpg?1783933378'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/7/a/7a61b1a6-a75f-4'
                '7b0-b215-de9708b6d773.jpg?1783933378'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '1593ea18-2f2f-4ab4-83fb-6ccc0bec8a90',
        'name': "Kodama's Reach",
        'name_normalized': "kodama's reach",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{G}',
        'cmc': 3.0,
        'type_line': 'Sorcery — Arcane',
        'oracle_text': (
            'Search your library for up to two basic land cards, reveal t'
            'hose cards, put one onto the battlefield tapped and the othe'
            'r into your hand, then shuffle.'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 43,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/0/90c423cc-1264-4067'
                '-9c50-e7c88c68ef2d.jpg?1783904544'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/0/90c423cc-1264-406'
                '7-9c50-e7c88c68ef2d.jpg?1783904544'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/0/90c423cc-1264-4'
                '067-9c50-e7c88c68ef2d.jpg?1783904544'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '0237cccc-3161-4d91-8e69-e3d315dcb246',
        'name': 'Kopala, Warden of Waves',
        'name_normalized': 'kopala, warden of waves',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}{U}',
        'cmc': 3.0,
        'type_line': 'Legendary Creature — Merfolk Wizard',
        'oracle_text': (
            'Spells your opponents cast that target a Merfolk you control'
            ' cost {2} more to cast.\nAbilities your opponents activate th'
            'at target a Merfolk you control cost {2} more to activate.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4224,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/b/0b018020-73e0-437c'
                '-a130-298b2f738c6f.jpg?1783913886'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/b/0b018020-73e0-437'
                'c-a130-298b2f738c6f.jpg?1783913886'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/b/0b018020-73e0-4'
                '37c-a130-298b2f738c6f.jpg?1783913886'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '7b8528b0-71eb-4c9e-bed9-aa2d2e84038f',
        'name': 'Kozilek, Butcher of Truth',
        'name_normalized': 'kozilek, butcher of truth',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{10}',
        'cmc': 10.0,
        'type_line': 'Legendary Creature — Eldrazi',
        'oracle_text': (
            'When you cast this spell, draw four cards.\nAnnihilator 4 (Wh'
            'enever this creature attacks, defending player sacrifices fo'
            'ur permanents of their choice.)\nWhen Kozilek is put into a g'
            'raveyard from anywhere, its owner shuffles their graveyard into their library.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': ['Annihilator'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1107,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/d/2/d27cf7b7-7982-46bd'
                '-a559-7789c0e74bae.jpg?1783921940'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/d/2/d27cf7b7-7982-46b'
                'd-a559-7789c0e74bae.jpg?1783921940'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/d/2/d27cf7b7-7982-4'
                '6bd-a559-7789c0e74bae.jpg?1783921940'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '5f694f2d-9349-4988-b2b4-788136d4293e',
        'name': "Kraum, Ludevic's Opus",
        'name_normalized': "kraum, ludevic's opus",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}{U}{R}',
        'cmc': 5.0,
        'type_line': 'Legendary Creature — Zombie Horror',
        'oracle_text': (
            'Flying, haste\nWhenever an opponent casts their second spell '
            'each turn, draw a card.\nPartner (You can have two commanders'
            ' if both have partner.)'
        ),
        'colors': ['R', 'U'],
        'color_identity': ['R', 'U'],
        'keywords': ['Flying', 'Haste', 'Partner'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 7021,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/5/557fcd17-6cb3-414a'
                '-b2b1-ea9ae32e5aec.jpg?1783937084'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/5/557fcd17-6cb3-414'
                'a-b2b1-ea9ae32e5aec.jpg?1783937084'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/5/557fcd17-6cb3-4'
                '14a-b2b1-ea9ae32e5aec.jpg?1783937084'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'e7125493-febc-4e8e-abdc-5fc4f94a281c',
        'name': 'Kumena, Tyrant of Orazca',
        'name_normalized': 'kumena, tyrant of orazca',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{G}{U}',
        'cmc': 3.0,
        'type_line': 'Legendary Creature — Merfolk Shaman',
        'oracle_text': (
            "Tap another untapped Merfolk you control: Kumena can't be bl"
            'ocked this turn.\nTap three untapped Merfolk you control: Dra'
            'w a card.\nTap five untapped Merfolk you control: Put a +1/+1'
            ' counter on each Merfolk you control.'
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 5434,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/e/aebcbb35-2973-41bf'
                '-811a-e2413ef45c3e.jpg?1783913849'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/e/aebcbb35-2973-41b'
                'f-811a-e2413ef45c3e.jpg?1783913849'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/e/aebcbb35-2973-4'
                '1bf-811a-e2413ef45c3e.jpg?1783913849'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'f885ee54-3b26-4d61-9783-3930b0e625aa',
        'name': "Lat-Nam's Legacy",
        'name_normalized': "lat-nam's legacy",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Shuffle a card from your hand into your library. If you do, '
            "draw two cards at the beginning of the next turn's upkeep."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 16612,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/e/ce13ff7b-a03c-488f'
                '-a140-2c03b64fe218.jpg?1783942633'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/e/ce13ff7b-a03c-488'
                'f-a140-2c03b64fe218.jpg?1783942633'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/e/ce13ff7b-a03c-4'
                '88f-a140-2c03b64fe218.jpg?1783942633'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'ca204b66-8d0c-431a-8d34-282f7c2d17da',
        'name': 'Lightning Greaves',
        'name_normalized': 'lightning greaves',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact — Equipment',
        'oracle_text': (
            "Equipped creature has haste and shroud. (It can't be the tar"
            'get of spells or abilities.)\nEquip {0}'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': ['Equip'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 13,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/5/659ef698-96ea-4fa9'
                '-b63c-0da93a2d1e78.jpg?1793197566'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/5/659ef698-96ea-4fa'
                '9-b63c-0da93a2d1e78.jpg?1793197566'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/5/659ef698-96ea-4'
                'fa9-b63c-0da93a2d1e78.jpg?1793197566'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'ee6099b0-fb1f-42f1-b862-7708c6e36d05',
        'name': "Lion's Eye Diamond",
        'name_normalized': "lion's eye diamond",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{0}',
        'cmc': 0.0,
        'type_line': 'Artifact',
        'oracle_text': (
            'Discard your hand, Sacrifice this artifact: Add three mana o'
            'f any one color. Activate only as an instant.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 732,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/7/5/758f95f8-bcb0-43ae'
                '-b474-56ebd855951e.jpg?1783939234'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/7/5/758f95f8-bcb0-43a'
                'e-b474-56ebd855951e.jpg?1783939234'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/7/5/758f95f8-bcb0-4'
                '3ae-b474-56ebd855951e.jpg?1783939234'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': '765863c8-1be0-4bb1-9e9c-db7701cffde3',
        'name': 'Lonely Sandbar',
        'name_normalized': 'lonely sandbar',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'This land enters tapped.\n{T}: Add {U}.\nCycling {U} ({U}, Dis'
            'card this card: Draw a card.)'
        ),
        'colors': [],
        'color_identity': ['U'],
        'keywords': ['Cycling'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1157,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/2/42f8591e-df30-49ec'
                '-962c-a75d32e6d9f5.jpg?1783906010'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/2/42f8591e-df30-49e'
                'c-962c-a75d32e6d9f5.jpg?1783906010'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/2/42f8591e-df30-4'
                '9ec-962c-a75d32e6d9f5.jpg?1783906010'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'cc7f290f-ca00-4285-9bdb-4b4402444f30',
        'name': 'Lord of Atlantis',
        'name_normalized': 'lord of atlantis',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}{U}',
        'cmc': 2.0,
        'type_line': 'Creature — Merfolk',
        'oracle_text': (
            "Other Merfolk get +1/+1 and have islandwalk. (They can't be "
            'blocked as long as defending player controls an Island.)'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4968,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/9/a9407b60-8921-4531'
                '-bdbe-9a82aaa38d28.jpg?1783943280'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/9/a9407b60-8921-453'
                '1-bdbe-9a82aaa38d28.jpg?1783943280'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/9/a9407b60-8921-4'
                '531-bdbe-9a82aaa38d28.jpg?1783943280'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '135cc078-1c45-465e-b0b9-7168c89f56f4',
        'name': 'Lotho, Corrupt Shirriff',
        'name_normalized': 'lotho, corrupt shirriff',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{W}{B}',
        'cmc': 2.0,
        'type_line': 'Legendary Creature — Halfling Rogue',
        'oracle_text': (
            'Whenever a player casts their second spell each turn, you lo'
            "se 1 life and create a Treasure token. (It's an artifact wit"
            'h "{T}, Sacrifice this token: Add one mana of any color.")'
        ),
        'colors': ['B', 'W'],
        'color_identity': ['B', 'W'],
        'keywords': ['Treasure'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 406,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/e/ce01ff8f-a037-484f'
                '-9148-c847ffaabc5a.jpg?1783916251'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/e/ce01ff8f-a037-484'
                'f-9148-c847ffaabc5a.jpg?1783916251'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/e/ce01ff8f-a037-4'
                '84f-9148-c847ffaabc5a.jpg?1783916251'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '32e5339e-9e4f-46f8-b305-f9d6d3ba8bb5',
        'name': 'Lotus Petal',
        'name_normalized': 'lotus petal',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{0}',
        'cmc': 0.0,
        'type_line': 'Artifact',
        'oracle_text': '{T}, Sacrifice this artifact: Add one mana of any color.',
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 117,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/8/f85ab5f9-508e-45de'
                '-8fa1-ce1f16552ffc.jpg?1783938446'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/8/f85ab5f9-508e-45d'
                'e-8fa1-ce1f16552ffc.jpg?1783938446'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/8/f85ab5f9-508e-4'
                '5de-8fa1-ce1f16552ffc.jpg?1783938446'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': 'd0ee5bdc-2b69-4b73-9a20-ffcc18783b29',
        'name': 'Mana Confluence',
        'name_normalized': 'mana confluence',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': '{T}, Pay 1 life: Add one mana of any color.',
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 114,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/0/504a69eb-3c2d-4bb1'
                '-b117-252b15acf0c2.jpg?1783939402'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/0/504a69eb-3c2d-4bb'
                '1-b117-252b15acf0c2.jpg?1783939402'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/0/504a69eb-3c2d-4'
                'bb1-b117-252b15acf0c2.jpg?1783939402'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '736892cb-a34b-4bb9-b56c-e26e3db207a2',
        'name': 'Mana Vault',
        'name_normalized': 'mana vault',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}',
        'cmc': 1.0,
        'type_line': 'Artifact',
        'oracle_text': (
            "This artifact doesn't untap during your untap step.\nAt the b"
            'eginning of your upkeep, you may pay {4}. If you do, untap t'
            'his artifact.\nAt the beginning of your draw step, if this ar'
            'tifact is tapped, it deals 1 damage to you.\n{T}: Add {C}{C}{C}.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 154,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/1/c1a31d52-a407-4ded'
                '-bfca-cc812f11afa0.jpg?1783921790'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/1/c1a31d52-a407-4de'
                'd-bfca-cc812f11afa0.jpg?1783921790'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/1/c1a31d52-a407-4'
                'ded-bfca-cc812f11afa0.jpg?1783921790'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': 'dab520d0-20b4-4273-ba6b-eb07f85ea433',
        'name': 'Marsh Flats',
        'name_normalized': 'marsh flats',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}, Pay 1 life, Sacrifice this land: Search your library fo'
            'r a Plains or Swamp card, put it onto the battlefield, then shuffle.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 51,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/d/9db3ba6d-eb7f-4f5b'
                '-9a3b-c6239c3baa42.jpg?1783926796'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/d/9db3ba6d-eb7f-4f5'
                'b-9a3b-c6239c3baa42.jpg?1783926796'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/d/9db3ba6d-eb7f-4'
                'f5b-9a3b-c6239c3baa42.jpg?1783926796'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'b133129d-1ffb-4b78-9f5b-852d163cc9b7',
        'name': 'Mass Polymorph',
        'name_normalized': 'mass polymorph',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{5}{U}',
        'cmc': 6.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'Exile all creatures you control, then reveal cards from the '
            'top of your library until you reveal that many creature card'
            's. Put all creature cards revealed this way onto the battlef'
            'ield, then shuffle the rest of the revealed cards into your library.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 8426,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/2/b29db023-28d0-411d'
                '-864a-8f1e22ae1f74.jpg?1789599820'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/2/b29db023-28d0-411'
                'd-864a-8f1e22ae1f74.jpg?1789599820'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/2/b29db023-28d0-4'
                '11d-864a-8f1e22ae1f74.jpg?1789599820'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '9f6ea9fe-eee5-4dca-a34e-c66d3e218716',
        'name': 'Master of the Pearl Trident',
        'name_normalized': 'master of the pearl trident',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}{U}',
        'cmc': 2.0,
        'type_line': 'Creature — Merfolk',
        'oracle_text': (
            'Other Merfolk creatures you control get +1/+1 and have islan'
            "dwalk. (They can't be blocked as long as defending player controls an Island.)"
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 3522,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/b/6b48dc56-667c-4fde'
                '-8175-952463e233cc.jpg?1783913884'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/b/6b48dc56-667c-4fd'
                'e-8175-952463e233cc.jpg?1783913884'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/b/6b48dc56-667c-4'
                'fde-8175-952463e233cc.jpg?1783913884'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '1a0770e6-b093-4439-baff-6889a50ba12e',
        'name': 'Mental Misstep',
        'name_normalized': 'mental misstep',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U/P}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            '({U/P} can be paid with either {U} or 2 life.)\nCounter targe'
            't spell with mana value 1.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 479,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/1/61e9c6df-1c84-4eab'
                '-9076-a4feb6347c10.jpg?1783941319'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/1/61e9c6df-1c84-4ea'
                'b-9076-a4feb6347c10.jpg?1783941319'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/1/61e9c6df-1c84-4'
                'eab-9076-a4feb6347c10.jpg?1783941319'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '24b5dbe3-578a-4897-8215-e723f00a8f1a',
        'name': 'Merfolk Branchwalker',
        'name_normalized': 'merfolk branchwalker',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{G}',
        'cmc': 2.0,
        'type_line': 'Creature — Merfolk Scout',
        'oracle_text': (
            'When this creature enters, it explores. (Reveal the top card'
            " of your library. Put that card into your hand if it's a lan"
            'd. Otherwise, put a +1/+1 counter on this creature, then put'
            ' the card back or put it into your graveyard.)'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': ['Explore'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 17229,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/7/47dacb66-f50c-4159'
                '-a6b1-0917d85a4ff8.jpg?1783908631'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/7/47dacb66-f50c-415'
                '9-a6b1-0917d85a4ff8.jpg?1783908631'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/7/47dacb66-f50c-4'
                '159-a6b1-0917d85a4ff8.jpg?1783908631'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '2f1019df-3e76-446c-ba33-f9dfe56b10bf',
        'name': 'Merfolk Cave-Diver',
        'name_normalized': 'merfolk cave-diver',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}',
        'cmc': 3.0,
        'type_line': 'Creature — Merfolk Scout',
        'oracle_text': (
            'Whenever a creature you control explores, this creature gets'
            " +1/+0 until end of turn and can't be blocked this turn."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Explore'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 10221,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/e/6e0fe81c-b8ef-49ff'
                '-8743-f03d0220cb9e.jpg?1783913792'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/e/6e0fe81c-b8ef-49f'
                'f-8743-f03d0220cb9e.jpg?1783913792'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/e/6e0fe81c-b8ef-4'
                '9ff-8743-f03d0220cb9e.jpg?1783913792'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'be56dfea-1ece-4f06-b1cc-d7425b5018b4',
        'name': 'Merfolk Mistbinder',
        'name_normalized': 'merfolk mistbinder',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{G}{U}',
        'cmc': 2.0,
        'type_line': 'Creature — Merfolk Shaman',
        'oracle_text': 'Other Merfolk you control get +1/+1.',
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 6566,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/5/f5c2c19b-2cac-4073'
                '-8d02-277cf42ae1ce.jpg?1783913846'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/5/f5c2c19b-2cac-407'
                '3-8d02-277cf42ae1ce.jpg?1783913846'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/5/f5c2c19b-2cac-4'
                '073-8d02-277cf42ae1ce.jpg?1783913846'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '5d2ccaa4-4815-4987-889f-d08c4d1e7a8e',
        'name': 'Merfolk Skydiver',
        'name_normalized': 'merfolk skydiver',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{G}{U}',
        'cmc': 2.0,
        'type_line': 'Creature — Merfolk Mutant',
        'oracle_text': (
            'Flying\nWhen this creature enters, put a +1/+1 counter on tar'
            'get creature you control.\n{3}{G}{U}: Proliferate. (Choose an'
            'y number of permanents and/or players, then give each anothe'
            'r counter of each kind already there.)'
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': ['Flying', 'Proliferate'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 6890,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/b/bb8fcaa7-3430-4de1'
                '-854a-77b7bef59864.jpg?1783913848'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/b/bb8fcaa7-3430-4de'
                '1-854a-77b7bef59864.jpg?1783913848'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/b/bb8fcaa7-3430-4'
                'de1-854a-77b7bef59864.jpg?1783913848'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '16aba9af-7a12-4c3d-87eb-06278921cb7c',
        'name': 'Merfolk Sovereign',
        'name_normalized': 'merfolk sovereign',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}{U}',
        'cmc': 3.0,
        'type_line': 'Creature — Merfolk Noble',
        'oracle_text': (
            'Other Merfolk creatures you control get +1/+1.\n{T}: Target M'
            "erfolk creature can't be blocked this turn."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4186,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/c/ac545978-ad30-4c6b'
                '-8add-3edd6c0eb7f3.jpg?1783913884'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/c/ac545978-ad30-4c6'
                'b-8add-3edd6c0eb7f3.jpg?1783913884'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/c/ac545978-ad30-4'
                'c6b-8add-3edd6c0eb7f3.jpg?1783913884'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '6b7e6ae4-2ee1-44bf-ac93-79fc87494515',
        'name': 'Merrow Reejerey',
        'name_normalized': 'merrow reejerey',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}',
        'cmc': 3.0,
        'type_line': 'Creature — Merfolk Soldier',
        'oracle_text': (
            'Other Merfolk creatures you control get +1/+1.\nWhenever you '
            'cast a Merfolk spell, you may tap or untap target permanent.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4055,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/a/6ae8ea86-46c3-4855'
                '-92e9-7906e554becb.jpg?1783913884'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/a/6ae8ea86-46c3-485'
                '5-92e9-7906e554becb.jpg?1783913884'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/a/6ae8ea86-46c3-4'
                '855-92e9-7906e554becb.jpg?1783913884'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '1f91297a-ec2b-4ea8-9198-aa1daac20ff8',
        'name': 'Metallic Mimic',
        'name_normalized': 'metallic mimic',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact Creature — Shapeshifter',
        'oracle_text': (
            'As this creature enters, choose a creature type.\nThis creatu'
            're is the chosen type in addition to its other types.\nEach o'
            'ther creature you control of the chosen type enters with an '
            'additional +1/+1 counter on it.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 926,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/2/6/2623640e-51bb-4aba'
                '-a31f-1b6d170f58f6.jpg?1783903217'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/2/6/2623640e-51bb-4ab'
                'a-a31f-1b6d170f58f6.jpg?1783903217'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/2/6/2623640e-51bb-4'
                'aba-a31f-1b6d170f58f6.jpg?1783903217'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '7d5149c6-0e7e-438c-a554-5235c85e2426',
        'name': 'Metallurgic Summonings',
        'name_normalized': 'metallurgic summonings',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}{U}{U}',
        'cmc': 5.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'Whenever you cast an instant or sorcery spell, create an X/X'
            ' colorless Construct artifact creature token, where X is tha'
            "t spell's mana value.\n{3}{U}{U}, Exile this enchantment: Ret"
            'urn all instant and sorcery cards from your graveyard to you'
            'r hand. Activate only if you control six or more artifacts.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4161,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/3/a/3a769d7e-c749-4845'
                '-ba87-808f0386df80.jpg?1783927564'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/3/a/3a769d7e-c749-484'
                '5-ba87-808f0386df80.jpg?1783927564'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/3/a/3a769d7e-c749-4'
                '845-ba87-808f0386df80.jpg?1783927564'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c68faebc-b2cd-461b-b93e-e1fcd4816810',
        'name': 'Midnight Clock',
        'name_normalized': 'midnight clock',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}',
        'cmc': 3.0,
        'type_line': 'Artifact',
        'oracle_text': (
            '{T}: Add {U}.\n{2}{U}: Put an hour counter on this artifact.\n'
            'At the beginning of each upkeep, put an hour counter on this'
            ' artifact.\nWhen the twelfth hour counter is put on this arti'
            'fact, shuffle your hand and graveyard into your library, the'
            'n draw seven cards. Exile this artifact.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 677,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/b/0b3c33b7-5b15-4b61'
                '-bfd6-1ffa823eb28a.jpg?1783911941'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/b/0b3c33b7-5b15-4b6'
                '1-bfd6-1ffa823eb28a.jpg?1783911941'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/b/0b3c33b7-5b15-4'
                'b61-bfd6-1ffa823eb28a.jpg?1783911941'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c97361b5-af16-4a7b-af85-a429dbaf4ad2',
        'name': 'Mind Stone',
        'name_normalized': 'mind stone',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact',
        'oracle_text': (
            '{T}: Add {C}.\n{1}, {T}, Sacrifice this artifact: Draw a card.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 31,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/9/091600ae-6578-4353'
                '-8e0f-d170f555bcd0.jpg?1793965409'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/9/091600ae-6578-435'
                '3-8e0f-d170f555bcd0.jpg?1793965409'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/9/091600ae-6578-4'
                '353-8e0f-d170f555bcd0.jpg?1793965409'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '48712d36-5c13-4ded-87a4-68106da4a5cd',
        'name': 'Mindbreak Trap',
        'name_normalized': 'mindbreak trap',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}{U}',
        'cmc': 4.0,
        'type_line': 'Instant — Trap',
        'oracle_text': (
            'If an opponent cast three or more spells this turn, you may '
            "pay {0} rather than pay this spell's mana cost.\nExile any nu"
            'mber of target spells.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 556,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/f/4f51140b-6254-431a'
                '-8810-94307bfdfbbe.jpg?1783942162'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/f/4f51140b-6254-431'
                'a-8810-94307bfdfbbe.jpg?1783942162'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/f/4f51140b-6254-4'
                '31a-8810-94307bfdfbbe.jpg?1783942162'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '5963e0ef-e0bc-4611-ad4f-813a4c0eacfb',
        'name': "Mishra's Factory",
        'name_normalized': "mishra's factory",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}: Add {C}.\n{1}: This land becomes a 2/2 Assembly-Worker a'
            "rtifact creature until end of turn. It's still a land.\n{T}: "
            'Target Assembly-Worker creature gets +1/+1 until end of turn.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 3341,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/e/6e9fec20-a52c-42c0'
                '-9928-c572d9e1b21f.jpg?1783918402'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/e/6e9fec20-a52c-42c'
                '0-9928-c572d9e1b21f.jpg?1783918402'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/e/6e9fec20-a52c-4'
                '2c0-9928-c572d9e1b21f.jpg?1783918402'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '808d5a67-8c38-42f5-9413-8771d8b4ae38',
        'name': 'Mistcaller',
        'name_normalized': 'mistcaller',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}',
        'cmc': 1.0,
        'type_line': 'Creature — Merfolk Wizard',
        'oracle_text': (
            'Sacrifice this creature: Until end of turn, if a nontoken cr'
            "eature would enter and it wasn't cast, exile it instead."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 15646,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/3/a35c1bd0-3d1a-4e46'
                '-b74d-11db6867e0d7.jpg?1783934583'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/3/a35c1bd0-3d1a-4e4'
                '6-b74d-11db6867e0d7.jpg?1783934583'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/3/a35c1bd0-3d1a-4'
                'e46-b74d-11db6867e0d7.jpg?1783934583'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '09dd85aa-47bc-4713-a9b9-8b52ff2285ed',
        'name': 'Misty Rainforest',
        'name_normalized': 'misty rainforest',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}, Pay 1 life, Sacrifice this land: Search your library fo'
            'r a Forest or Island card, put it onto the battlefield, then shuffle.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 41,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/8/88231c0d-0cc8-44ec'
                '-bf95-81d1710ac141.jpg?1783926795'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/8/88231c0d-0cc8-44e'
                'c-bf95-81d1710ac141.jpg?1783926795'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/8/88231c0d-0cc8-4'
                '4ec-bf95-81d1710ac141.jpg?1783926795'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'aa41e0e6-d04e-48d6-8450-02b972dd0bb1',
        'name': 'Mnemonic Betrayal',
        'name_normalized': 'mnemonic betrayal',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}{B}',
        'cmc': 3.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            "Exile all opponents' graveyards. You may cast spells from am"
            'ong those cards this turn, and mana of any type can be spent'
            ' to cast them. At the beginning of the next end step, if any'
            " of those cards remain exiled, return them to their owners' "
            'graveyards.\nExile Mnemonic Betrayal.'
        ),
        'colors': ['B', 'U'],
        'color_identity': ['B', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 2616,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/5/a5cf45aa-ed34-4add'
                '-a2ec-fc11f8c15ffa.jpg?1783934127'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/5/a5cf45aa-ed34-4ad'
                'd-a2ec-fc11f8c15ffa.jpg?1783934127'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/5/a5cf45aa-ed34-4'
                'add-a2ec-fc11f8c15ffa.jpg?1783934127'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'bd004c9d-771e-4e63-a97d-a2259c096af8',
        'name': 'Morphic Pool',
        'name_normalized': 'morphic pool',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'This land enters tapped unless you have two or more opponent'
            's.\n{T}: Add {U} or {B}.'
        ),
        'colors': [],
        'color_identity': ['B', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 145,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/6/5667b84e-38d1-4583'
                '-80ec-2c4584a81ee8.jpg?1793021331'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/6/5667b84e-38d1-458'
                '3-80ec-2c4584a81ee8.jpg?1793021331'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/6/5667b84e-38d1-4'
                '583-80ec-2c4584a81ee8.jpg?1793021331'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '7cb9e29f-835f-4155-a2a5-4b778866c773',
        'name': 'Mosswort Bridge',
        'name_normalized': 'mosswort bridge',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'Hideaway 4 (When this land enters, look at the top four card'
            's of your library, exile one face down, then put the rest on'
            ' the bottom in a random order.)\nThis land enters tapped.\n{T}'
            ': Add {G}.\n{G}, {T}: You may play the exiled card without pa'
            'ying its mana cost if creatures you control have total power 10 or greater.'
        ),
        'colors': [],
        'color_identity': ['G'],
        'keywords': ['Hideaway'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 201,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/b/fbf2148a-e8d8-453f'
                '-9901-2941bf0d15d4.jpg?1793281466'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/b/fbf2148a-e8d8-453'
                'f-9901-2941bf0d15d4.jpg?1793281466'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/b/fbf2148a-e8d8-4'
                '53f-9901-2941bf0d15d4.jpg?1793281466'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'f3c5978a-70fa-431f-933b-b954bd0db0ea',
        'name': 'Mox Diamond',
        'name_normalized': 'mox diamond',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{0}',
        'cmc': 0.0,
        'type_line': 'Artifact',
        'oracle_text': (
            'If this artifact would enter, you may discard a land card in'
            'stead. If you do, put this artifact onto the battlefield. If'
            " you don't, put it into its owner's graveyard.\n{T}: Add one mana of any color."
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 250,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/f/bf9fecfd-d122-422f'
                '-bd0a-5bf69b434dfe.jpg?1783938445'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/f/bf9fecfd-d122-422'
                'f-bd0a-5bf69b434dfe.jpg?1783938445'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/f/bf9fecfd-d122-4'
                '22f-bd0a-5bf69b434dfe.jpg?1783938445'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': 'de2440de-e948-4811-903c-0bbe376ff64d',
        'name': 'Mox Opal',
        'name_normalized': 'mox opal',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{0}',
        'cmc': 0.0,
        'type_line': 'Legendary Artifact',
        'oracle_text': (
            'Metalcraft — {T}: Add one mana of any color. Activate only i'
            'f you control three or more artifacts.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': ['Metalcraft'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 246,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/6/56001a36-126b-4c08'
                '-af98-a6cc4d84210e.jpg?1797246675'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/6/56001a36-126b-4c0'
                '8-af98-a6cc4d84210e.jpg?1797246675'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/6/56001a36-126b-4'
                'c08-af98-a6cc4d84210e.jpg?1797246675'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': '6b3cc59a-7ea5-4eb5-9bf9-5a9c07f80e2b',
        'name': 'Mutavault',
        'name_normalized': 'mutavault',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}: Add {C}.\n{1}: This land becomes a 2/2 creature with all'
            " creature types until end of turn. It's still a land."
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1887,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/6/064a2fe8-0867-420f'
                '-b35c-71c3231a73ed.jpg?1793281468'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/6/064a2fe8-0867-420'
                'f-b35c-71c3231a73ed.jpg?1793281468'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/6/064a2fe8-0867-4'
                '20f-b35c-71c3231a73ed.jpg?1793281468'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '2549bc57-9ffb-4053-9f10-f2a5f792b845',
        'name': 'Myriad Landscape',
        'name_normalized': 'myriad landscape',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'This land enters tapped.\n{T}: Add {C}.\n{2}, {T}, Sacrifice t'
            'his land: Search your library for up to two basic land cards'
            ' that share a land type, put them onto the battlefield tapped, then shuffle.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 32,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/0/a0e2098f-1d94-491a'
                '-a7e9-a45a9f69e3a8.jpg?1783906009'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/0/a0e2098f-1d94-491'
                'a-a7e9-a45a9f69e3a8.jpg?1783906009'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/0/a0e2098f-1d94-4'
                '91a-a7e9-a45a9f69e3a8.jpg?1783906009'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '8a52f3c0-2552-4425-b2e3-5496eb2232a7',
        'name': 'Mystic Remora',
        'name_normalized': 'mystic remora',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}',
        'cmc': 1.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'Cumulative upkeep {1} (At the beginning of your upkeep, put '
            'an age counter on this permanent, then sacrifice it unless y'
            'ou pay its upkeep cost for each age counter on it.)\nWhenever'
            ' an opponent casts a noncreature spell, you may draw a card '
            'unless that player pays {4}.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Cumulative upkeep'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 103,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/0/40140991-cffa-4b52'
                '-9a25-37e9a8aa9ddd.jpg?1783918491'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/0/40140991-cffa-4b5'
                '2-9a25-37e9a8aa9ddd.jpg?1783918491'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/0/40140991-cffa-4'
                'b52-9a25-37e9a8aa9ddd.jpg?1783918491'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '17b60106-a4c7-410a-8ac3-ec8e74e29a7c',
        'name': 'Mystic Sanctuary',
        'name_normalized': 'mystic sanctuary',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land — Island',
        'oracle_text': (
            '({T}: Add {U}.)\nThis land enters tapped unless you control t'
            'hree or more other Islands.\nWhen this land enters untapped, '
            'you may put target instant or sorcery card from your graveya'
            'rd on top of your library.'
        ),
        'colors': [],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 176,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/c/4cd86997-d7b9-4b5b'
                '-9488-11f5c679e4d3.jpg?1783903726'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/c/4cd86997-d7b9-4b5'
                'b-9488-11f5c679e4d3.jpg?1783903726'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/c/4cd86997-d7b9-4'
                'b5b-9488-11f5c679e4d3.jpg?1783903726'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'fb81f95c-70f8-4eb7-8d15-15d0ae23ec03',
        'name': 'Mystical Tutor',
        'name_normalized': 'mystical tutor',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Search your library for an instant or sorcery card, reveal i'
            't, then shuffle and put that card on top.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 166,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/3/6/36fa9a0b-b0c9-43ea'
                '-ba11-99d7982f974e.jpg?1783918491'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/3/6/36fa9a0b-b0c9-43e'
                'a-ba11-99d7982f974e.jpg?1783918491'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/3/6/36fa9a0b-b0c9-4'
                '3ea-ba11-99d7982f974e.jpg?1783918491'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '94a844d2-0574-45a7-b347-e0e329767c42',
        'name': 'Necropotence',
        'name_normalized': 'necropotence',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{B}{B}{B}',
        'cmc': 3.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'Skip your draw step.\nWhenever you discard a card, exile that'
            ' card from your graveyard.\nPay 1 life: Exile the top card of'
            ' your library face down. Put that card into your hand at the'
            ' beginning of your next end step.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 527,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/8/c89c6895-b0f8-444a'
                '-9c89-c6b4fd027b3e.jpg?1783935537'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/8/c89c6895-b0f8-444'
                'a-9c89-c6b4fd027b3e.jpg?1783935537'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/8/c89c6895-b0f8-4'
                '44a-9c89-c6b4fd027b3e.jpg?1783935537'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c45e96cb-2539-4e00-9fff-782a182c2f4b',
        'name': 'Nezahal, Primal Tide',
        'name_normalized': 'nezahal, primal tide',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{5}{U}{U}',
        'cmc': 7.0,
        'type_line': 'Legendary Creature — Elder Dinosaur',
        'oracle_text': (
            "This spell can't be countered.\nYou have no maximum hand size"
            '.\nWhenever an opponent casts a noncreature spell, draw a car'
            'd.\nDiscard three cards: Exile Nezahal. Return it to the batt'
            "lefield tapped under its owner's control at the beginning of the next end step."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1152,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/9/a959b40d-dd8c-49d8'
                '-8003-744d0c877b04.jpg?1783928719'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/9/a959b40d-dd8c-49d'
                '8-8003-744d0c877b04.jpg?1783928719'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/9/a959b40d-dd8c-4'
                '9d8-8003-744d0c877b04.jpg?1783928719'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '4cb86fb6-3e06-4c67-aee0-d5952178f664',
        'name': 'Nicanzil, Current Conductor',
        'name_normalized': 'nicanzil, current conductor',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{G}{U}',
        'cmc': 2.0,
        'type_line': 'Legendary Creature — Merfolk Scout',
        'oracle_text': (
            'Whenever a creature you control explores a land card, you ma'
            'y put a land card from your hand onto the battlefield tapped'
            '.\nWhenever a creature you control explores a nonland card, p'
            'ut a +1/+1 counter on Nicanzil.'
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': ['Explore'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 5633,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/e/5e6f4aba-3500-4fb7'
                '-ab78-02f63c03778a.jpg?1783913730'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/e/5e6f4aba-3500-4fb'
                '7-ab78-02f63c03778a.jpg?1783913730'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/e/5e6f4aba-3500-4'
                'fb7-ab78-02f63c03778a.jpg?1783913730'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '84dc18f0-8225-4b40-a165-b10321e41769',
        'name': 'Nykthos, Shrine to Nyx',
        'name_normalized': 'nykthos, shrine to nyx',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Legendary Land',
        'oracle_text': (
            '{T}: Add {C}.\n{2}, {T}: Choose a color. Add an amount of man'
            'a of that color equal to your devotion to that color. (Your '
            'devotion to a color is the number of mana symbols of that co'
            'lor in the mana costs of permanents you control.)'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 163,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/3/834b27a0-dfd7-4f96'
                '-8cde-cacac4b24acc.jpg?1783939713'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/3/834b27a0-dfd7-4f9'
                '6-8cde-cacac4b24acc.jpg?1783939713'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/3/834b27a0-dfd7-4'
                'f96-8cde-cacac4b24acc.jpg?1783939713'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '1f438b8f-fe23-4f3b-ab2e-f6c33676c462',
        'name': 'Opposition Agent',
        'name_normalized': 'opposition agent',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{B}',
        'cmc': 3.0,
        'type_line': 'Creature — Human Rogue',
        'oracle_text': (
            "Flash\nYou control your opponents while they're searching the"
            'ir libraries.\nWhile an opponent is searching their library, '
            'they exile each card they find. You may play those cards for'
            ' as long as they remain exiled, and you may spend mana as th'
            'ough it were mana of any color to cast them.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': ['Flash'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 605,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/8/086f97e9-8b62-44f3'
                '-b467-149c2ac5ca78.jpg?1783928831'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/8/086f97e9-8b62-44f'
                '3-b467-149c2ac5ca78.jpg?1783928831'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/8/086f97e9-8b62-4'
                '4f3-b467-149c2ac5ca78.jpg?1783928831'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'e88027a6-24cc-4a8b-86db-734f26149ea8',
        'name': 'Oran-Rief, the Vastwood',
        'name_normalized': 'oran-rief, the vastwood',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'This land enters tapped.\n{T}: Add {G}.\n{T}: Put a +1/+1 coun'
            'ter on each green creature that entered this turn.'
        ),
        'colors': [],
        'color_identity': ['G'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 760,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/d/4/d46d3ef7-b81f-42f4'
                '-9c1b-fa53f11eae65.jpg?1783903728'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/d/4/d46d3ef7-b81f-42f'
                '4-9c1b-fa53f11eae65.jpg?1783903728'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/d/4/d46d3ef7-b81f-4'
                '2f4-9c1b-fa53f11eae65.jpg?1783903728'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'ea5103f5-27e0-4eb1-902c-7f34652d6bf3',
        'name': 'Orcish Bowmasters',
        'name_normalized': 'orcish bowmasters',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{B}',
        'cmc': 2.0,
        'type_line': 'Creature — Orc Archer',
        'oracle_text': (
            'Flash\nWhen this creature enters and whenever an opponent dra'
            'ws a card except the first one they draw in each of their dr'
            'aw steps, this creature deals 1 damage to any target. Then amass Orcs 1.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': ['Amass', 'Flash'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 269,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/7/c/7c024bae-5631-4e20'
                '-ac69-df392ac9e109.jpg?1783916299'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/7/c/7c024bae-5631-4e2'
                '0-ac69-df392ac9e109.jpg?1783916299'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/7/c/7c024bae-5631-4'
                'e20-ac69-df392ac9e109.jpg?1783916299'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '3a940dfa-a026-4969-8981-ef90cdfbe9ef',
        'name': 'Ornithopter of Paradise',
        'name_normalized': 'ornithopter of paradise',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact Creature — Thopter',
        'oracle_text': (
            'Flying\n{T}: Add one mana of any color.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': ['Flying'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 218,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/3/5/35e7c881-23a9-4703'
                '-b29f-a9e7a600e9e4.jpg?1783908822'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/3/5/35e7c881-23a9-470'
                '3-b29f-a9e7a600e9e4.jpg?1783908822'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/3/5/35e7c881-23a9-4'
                '703-b29f-a9e7a600e9e4.jpg?1783908822'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'e9b6a394-691c-425a-9307-76d8edc7375e',
        'name': 'Otawara, Soaring City',
        'name_normalized': 'otawara, soaring city',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Legendary Land',
        'oracle_text': (
            '{T}: Add {U}.\nChannel — {3}{U}, Discard this card: Return ta'
            'rget artifact, creature, enchantment, or planeswalker to its'
            " owner's hand. This ability costs {1} less to activate for e"
            'ach legendary creature you control.'
        ),
        'colors': [],
        'color_identity': ['U'],
        'keywords': ['Channel'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 90,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/8/486d7edc-d983-41f0'
                '-8b78-c99aecd72996.jpg?1783923816'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/8/486d7edc-d983-41f'
                '0-8b78-c99aecd72996.jpg?1783923816'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/8/486d7edc-d983-4'
                '1f0-8b78-c99aecd72996.jpg?1783923816'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'f3e213a4-ba5a-468a-93b3-c0a34e1bd725',
        'name': 'Pact of Negation',
        'name_normalized': 'pact of negation',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{0}',
        'cmc': 0.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Counter target spell.\nAt the beginning of your next upkeep, '
            "pay {3}{U}{U}. If you don't, you lose the game."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 374,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/e/1ed4c0bb-b710-44a1'
                '-b8bc-6bd11c27b8b8.jpg?1783927843'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/e/1ed4c0bb-b710-44a'
                '1-b8bc-6bd11c27b8b8.jpg?1783927843'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/e/1ed4c0bb-b710-4'
                '4a1-b8bc-6bd11c27b8b8.jpg?1783927843'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'b473e293-59e3-4e04-acf2-622604aeb25f',
        'name': 'Path of Ancestry',
        'name_normalized': 'path of ancestry',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'This land enters tapped.\n{T}: Add one mana of any color in y'
            "our commander's color identity. When that mana is spent to c"
            'ast a creature spell that shares a creature type with your c'
            'ommander, scry 1. (Look at the top card of your library. You'
            ' may put that card on the bottom.)'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': ['Scry'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 15,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/a/4ac05a29-0722-4d8b'
                '-80e9-a46c38491c14.jpg?1793021342'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/a/4ac05a29-0722-4d8'
                'b-80e9-a46c38491c14.jpg?1793021342'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/a/4ac05a29-0722-4'
                'd8b-80e9-a46c38491c14.jpg?1793021342'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c7a15ca4-085f-4d92-8387-c3711c04c8fa',
        'name': 'Plateau',
        'name_normalized': 'plateau',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land — Mountain Plains',
        'oracle_text': '({T}: Add {R} or {W}.)',
        'colors': [],
        'color_identity': ['R', 'W'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 433,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/b/bb979a96-a57d-4fb5'
                '-8ebe-0bd398272abe.jpg?1783939220'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/b/bb979a96-a57d-4fb'
                '5-8ebe-0bd398272abe.jpg?1783939220'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/b/bb979a96-a57d-4'
                'fb5-8ebe-0bd398272abe.jpg?1783939220'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'ef86989d-ce80-4e55-aece-7d11710eeffa',
        'name': 'Polluted Delta',
        'name_normalized': 'polluted delta',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}, Pay 1 life, Sacrifice this land: Search your library fo'
            'r an Island or Swamp card, put it onto the battlefield, then shuffle.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 36,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/e/6e288374-2b71-4ace'
                '-b1d2-a19fee6cb4af.jpg?1783911240'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/e/6e288374-2b71-4ac'
                'e-b1d2-a19fee6cb4af.jpg?1783911240'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/e/6e288374-2b71-4'
                'ace-b1d2-a19fee6cb4af.jpg?1783911240'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '99a3cea9-f4ab-4da3-a085-c09dc93fc8cb',
        'name': 'Pollywog Prodigy',
        'name_normalized': 'pollywog prodigy',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Creature — Frog Wizard',
        'oracle_text': (
            'Evolve (Whenever a creature you control enters, if that crea'
            'ture has greater power or toughness than this creature, put '
            'a +1/+1 counter on this creature.)\nWhenever an opponent cast'
            's a noncreature spell with mana value less than this creatur'
            "e's power, draw a card."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Evolve'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1332,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/4/94a020df-714b-4465'
                '-bfa2-ac15f27d8412.jpg?1783910733'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/4/94a020df-714b-446'
                '5-bfa2-ac15f27d8412.jpg?1783910733'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/4/94a020df-714b-4'
                '465-bfa2-ac15f27d8412.jpg?1783910733'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '039115f2-6322-4674-bc64-f21883ed375a',
        'name': 'Polymorph',
        'name_normalized': 'polymorph',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}{U}',
        'cmc': 4.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            "Destroy target creature. It can't be regenerated. Its contro"
            'ller reveals cards from the top of their library until they '
            'reveal a creature card. The player puts that card onto the b'
            'attlefield, then shuffles all other cards revealed this way into their library.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 7838,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/3/83d274f4-452b-4ff2'
                '-b026-83667e9ba98f.jpg?1783942389'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/3/83d274f4-452b-4ff'
                '2-b026-83667e9ba98f.jpg?1783942389'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/3/83d274f4-452b-4'
                'ff2-b026-83667e9ba98f.jpg?1783942389'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '02090581-61aa-4348-ad57-451be8ee91c2',
        'name': 'Ponder',
        'name_normalized': 'ponder',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}',
        'cmc': 1.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'Look at the top three cards of your library, then put them b'
            'ack in any order. You may shuffle.\nDraw a card.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 148,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/c/0cb673af-dae0-478c'
                '-a5d3-b697338f6c0e.jpg?1793281344'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/c/0cb673af-dae0-478'
                'c-a5d3-b697338f6c0e.jpg?1793281344'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/c/0cb673af-dae0-4'
                '78c-a5d3-b697338f6c0e.jpg?1793281344'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '05849bd6-8f38-4031-be2b-e2aa03beb8cc',
        'name': 'Pongify',
        'name_normalized': 'pongify',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            "Destroy target creature. It can't be regenerated. Its contro"
            'ller creates a 3/3 green Ape creature token.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 153,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/2/9/299aa687-97a4-4fdd'
                '-8e73-2069e20fae43.jpg?1793111884'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/2/9/299aa687-97a4-4fd'
                'd-8e73-2069e20fae43.jpg?1793111884'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/2/9/299aa687-97a4-4'
                'fdd-8e73-2069e20fae43.jpg?1793111884'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '6d56aeb1-0a50-46b6-abdb-cd6575a98dc3',
        'name': "Praetor's Grasp",
        'name_normalized': "praetor's grasp",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{B}{B}',
        'cmc': 3.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            "Search target opponent's library for a card and exile it fac"
            'e down. Then that player shuffles. You may play that card fo'
            'r as long as it remains exiled.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1741,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/5/9588be49-d9b5-4491'
                '-a5a0-10bcadc9f8b3.jpg?1783941311'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/5/9588be49-d9b5-449'
                '1-a5a0-10bcadc9f8b3.jpg?1783941311'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/5/9588be49-d9b5-4'
                '491-a5a0-10bcadc9f8b3.jpg?1783941311'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'ac641490-ca14-48d7-8cc4-b69ce984befa',
        'name': 'Preordain',
        'name_normalized': 'preordain',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}',
        'cmc': 1.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'Scry 2, then draw a card. (To scry 2, look at the top two ca'
            'rds of your library, then put any number of them on the bott'
            'om and the rest on top in any order.)'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Scry'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 213,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/d/d/dd29a0e5-c1de-4e8a'
                '-8866-715e9f9cde1f.jpg?1783907099'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/d/d/dd29a0e5-c1de-4e8'
                'a-8866-715e9f9cde1f.jpg?1783907099'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/d/d/dd29a0e5-c1de-4'
                'e8a-8866-715e9f9cde1f.jpg?1783907099'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '311e9368-696a-47e7-aa2f-3ef1b1a92e2b',
        'name': 'Prime Speaker Zegana',
        'name_normalized': 'prime speaker zegana',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{G}{G}{U}{U}',
        'cmc': 6.0,
        'type_line': 'Legendary Creature — Merfolk Wizard',
        'oracle_text': (
            'Prime Speaker Zegana enters with X +1/+1 counters on it, whe'
            're X is the greatest power among other creatures you control'
            '.\nWhen Prime Speaker Zegana enters, draw cards equal to its power.'
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 2938,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/d/2/d2f007b0-b578-44f8'
                '-be65-cd9e2ac56e09.jpg?1783908909'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/d/2/d2f007b0-b578-44f'
                '8-be65-cd9e2ac56e09.jpg?1783908909'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/d/2/d2f007b0-b578-4'
                '4f8-be65-cd9e2ac56e09.jpg?1783908909'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '97024e8e-dfde-4769-bc27-c3d6fad19e7c',
        'name': 'Proteus Staff',
        'name_normalized': 'proteus staff',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}',
        'cmc': 3.0,
        'type_line': 'Artifact',
        'oracle_text': (
            "{2}{U}, {T}: Put target creature on the bottom of its owner'"
            "s library. That creature's controller reveals cards from the"
            ' top of their library until they reveal a creature card. The'
            ' player puts that card onto the battlefield and the rest on '
            'the bottom of their library in any order. Activate only as a sorcery.'
        ),
        'colors': [],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 5538,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/e/6/e6fcedb4-4152-47c3'
                '-a97e-34f4483ff94d.jpg?1789599838'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/e/6/e6fcedb4-4152-47c'
                '3-a97e-34f4483ff94d.jpg?1789599838'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/e/6/e6fcedb4-4152-4'
                '7c3-a97e-34f4483ff94d.jpg?1789599838'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'ecc435e2-deb1-420a-a79f-01dd08747314',
        'name': 'Pyroblast',
        'name_normalized': 'pyroblast',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{R}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            "Choose one —\n• Counter target spell if it's blue.\n• Destroy "
            "target permanent if it's blue."
        ),
        'colors': ['R'],
        'color_identity': ['R'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 484,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/0/b029eb9a-dd7a-40c2'
                '-96c4-0063d9cc002c.jpg?1783937576'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/0/b029eb9a-dd7a-40c'
                '2-96c4-0063d9cc002c.jpg?1783937576'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/0/b029eb9a-dd7a-4'
                '0c2-96c4-0063d9cc002c.jpg?1783937576'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '37108cd4-bbab-4ce3-9ed6-f60e8422e703',
        'name': 'Ragavan, Nimble Pilferer',
        'name_normalized': 'ragavan, nimble pilferer',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{R}',
        'cmc': 1.0,
        'type_line': 'Legendary Creature — Monkey Pirate',
        'oracle_text': (
            'Whenever Ragavan deals combat damage to a player, create a T'
            "reasure token and exile the top card of that player's librar"
            'y. Until end of turn, you may cast that card.\nDash {1}{R} (Y'
            'ou may cast this spell for its dash cost. If you do, it gain'
            "s haste, and it's returned from the battlefield to its owner"
            "'s hand at the beginning of the next end step.)"
        ),
        'colors': ['R'],
        'color_identity': ['R'],
        'keywords': ['Treasure', 'Dash'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 285,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/9/a9738cda-adb1-47fb'
                '-9f4c-ecd930228c4d.jpg?1791803835'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/9/a9738cda-adb1-47f'
                'b-9f4c-ecd930228c4d.jpg?1791803835'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/9/a9738cda-adb1-4'
                '7fb-9f4c-ecd930228c4d.jpg?1791803835'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '8539f295-5d58-4436-a73a-b9277c4c7795',
        'name': 'Rampant Growth',
        'name_normalized': 'rampant growth',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{G}',
        'cmc': 2.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'Search your library for a basic land card, put that card ont'
            'o the battlefield tapped, then shuffle.'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 29,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/9/099c081d-06ae-4ca5'
                '-ab3b-f70d01509258.jpg?1793281421'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/9/099c081d-06ae-4ca'
                '5-ab3b-f70d01509258.jpg?1793281421'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/9/099c081d-06ae-4'
                'ca5-ab3b-f70d01509258.jpg?1793281421'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'cada3481-cc2b-4412-b9b5-0436af53aad2',
        'name': 'Ranger-Captain of Eos',
        'name_normalized': 'ranger-captain of eos',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{W}{W}',
        'cmc': 3.0,
        'type_line': 'Creature — Human Soldier Ranger',
        'oracle_text': (
            'When this creature enters, you may search your library for a'
            ' creature card with mana value 1 or less, reveal it, put it '
            'into your hand, then shuffle.\nSacrifice this creature: Your '
            "opponents can't cast noncreature spells this turn."
        ),
        'colors': ['W'],
        'color_identity': ['W'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 817,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/f/af3928b4-813a-4120'
                '-8799-de34235d60ac.jpg?1783933158'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/f/af3928b4-813a-412'
                '0-8799-de34235d60ac.jpg?1783933158'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/f/af3928b4-813a-4'
                '120-8799-de34235d60ac.jpg?1783933158'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '06692cd9-ac2f-4a32-8fd1-043ba3c0fe71',
        'name': 'Rapid Hybridization',
        'name_normalized': 'rapid hybridization',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            "Destroy target creature. It can't be regenerated. That creat"
            "ure's controller creates a 3/3 green Frog Lizard creature token."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 208,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/c/ccda5bda-5afd-4548'
                '-bd48-12c780bfa68b.jpg?1783903791'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/c/ccda5bda-5afd-454'
                '8-bd48-12c780bfa68b.jpg?1783903791'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/c/ccda5bda-5afd-4'
                '548-bd48-12c780bfa68b.jpg?1783903791'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '70dc830e-d05b-4fc7-88dd-879e140b3fbf',
        'name': 'Reality Shift',
        'name_normalized': 'reality shift',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Exile target creature. Its controller manifests the top card'
            ' of their library. (That player puts the top card of their l'
            'ibrary onto the battlefield face down as a 2/2 creature. If '
            "it's a creature card, it can be turned face up any time for its mana cost.)"
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Manifest'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 288,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/d/fd88231c-f193-4f11'
                '-8f1f-ff8d66ed9d8a.jpg?1793281352'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/d/fd88231c-f193-4f1'
                '1-8f1f-ff8d66ed9d8a.jpg?1793281352'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/d/fd88231c-f193-4'
                'f11-8f1f-ff8d66ed9d8a.jpg?1793281352'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c23e5b80-08d2-4e24-9908-fe2aa4f30f6f',
        'name': 'Reliquary Tower',
        'name_normalized': 'reliquary tower',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'You have no maximum hand size.\n{T}: Add {C}.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 10,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/3/13caa07e-3b72-4ee2'
                '-92c6-f119d02341f9.jpg?1793112056'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/3/13caa07e-3b72-4ee'
                '2-92c6-f119d02341f9.jpg?1793112056'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/3/13caa07e-3b72-4'
                'ee2-92c6-f119d02341f9.jpg?1793112056'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '814e321d-16fd-4f7b-a8d8-2b089be76f2c',
        'name': 'Resculpt',
        'name_normalized': 'resculpt',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Exile target artifact or creature. Its controller creates a '
            '4/4 blue and red Elemental creature token.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 948,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/4/5443f46d-03f9-468e'
                '-a78d-a059529b1151.jpg?1783903789'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/4/5443f46d-03f9-468'
                'e-a78d-a059529b1151.jpg?1783903789'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/4/5443f46d-03f9-4'
                '68e-a78d-a059529b1151.jpg?1783903789'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'aaadfe41-b2be-4183-b45e-a70e53a59d2e',
        'name': 'Retrofitter Foundry',
        'name_normalized': 'retrofitter foundry',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}',
        'cmc': 1.0,
        'type_line': 'Artifact',
        'oracle_text': (
            '{3}: Untap this artifact.\n{2}, {T}: Create a 1/1 colorless S'
            'ervo artifact creature token.\n{1}, {T}, Sacrifice a Servo: C'
            'reate a 1/1 colorless Thopter artifact creature token with f'
            'lying.\n{T}, Sacrifice a Thopter: Create a 4/4 colorless Cons'
            'truct artifact creature token.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4379,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/d/5da578b8-19e6-4068'
                '-9336-e7cd33c585f1.jpg?1783934323'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/d/5da578b8-19e6-406'
                '8-9336-e7cd33c585f1.jpg?1783934323'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/d/5da578b8-19e6-4'
                '068-9336-e7cd33c585f1.jpg?1783934323'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '744d6daa-2f93-43e1-88c0-0d9d5f9d111b',
        'name': 'Reweave',
        'name_normalized': 'reweave',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{5}{U}',
        'cmc': 6.0,
        'type_line': 'Instant — Arcane',
        'oracle_text': (
            "Target permanent's controller sacrifices it. If the player d"
            'oes, they reveal cards from the top of their library until t'
            'hey reveal a permanent card that shares a card type with the'
            ' sacrificed permanent, put that card onto the battlefield, t'
            'hen shuffle.\nSplice onto Arcane {2}{U}{U} (As you cast an Ar'
            'cane spell, you may reveal this card from your hand and pay '
            "its splice cost. If you do, add this card's effects to that spell.)"
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Splice'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 17274,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/f/4ff68016-80b4-4801'
                '-b796-5c5fdbc8faa1.jpg?1783944322'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/f/4ff68016-80b4-480'
                '1-b796-5c5fdbc8faa1.jpg?1783944322'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/f/4ff68016-80b4-4'
                '801-b796-5c5fdbc8faa1.jpg?1783944322'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '53236dd7-845a-444c-96d5-f41ed7325d8f',
        'name': 'Rhystic Study',
        'name_normalized': 'rhystic study',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}',
        'cmc': 3.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'Whenever an opponent casts a spell, you may draw a card unless that player pays {1}.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 46,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/f/9f37c5b6-a59c-45cd'
                '-9a99-e9357fe9ea1b.jpg?1783919146'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/f/9f37c5b6-a59c-45c'
                'd-9a99-e9357fe9ea1b.jpg?1783919146'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/f/9f37c5b6-a59c-4'
                '5cd-9a99-e9357fe9ea1b.jpg?1783919146'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '45bcebd0-5e93-4433-b92f-b4c161d04bd6',
        'name': 'Ripples of Potential',
        'name_normalized': 'ripples of potential',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Proliferate, then choose any number of permanents you contro'
            'l that had a counter put on them this way. Those permanents '
            'phase out. (To proliferate, choose any number of permanents '
            'and/or players, then give each another counter of each kind '
            'already there. Treat phased-out permanents and anything atta'
            "ched to them as though they don't exist until their controller's next turn.)"
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Proliferate'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 833,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/e/8e724c6d-3922-406f'
                '-b9e6-e478e1039416.jpg?1783906041'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/e/8e724c6d-3922-406'
                'f-b9e6-e478e1039416.jpg?1783906041'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/e/8e724c6d-3922-4'
                '06f-b9e6-e478e1039416.jpg?1783906041'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '8a2e53f9-8100-488f-8504-b59e9bd1cc29',
        'name': 'Rite of Flame',
        'name_normalized': 'rite of flame',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{R}',
        'cmc': 1.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'Add {R}{R}, then add {R} for each card named Rite of Flame in each graveyard.'
        ),
        'colors': ['R'],
        'color_identity': ['R'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 643,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/0/c062caf7-f0eb-44db'
                '-9f74-e6711a13fada.jpg?1783943336'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/0/c062caf7-f0eb-44d'
                'b-9f74-e6711a13fada.jpg?1783943336'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/0/c062caf7-f0eb-4'
                '4db-9f74-e6711a13fada.jpg?1783943336'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': 'f29dc596-2121-4421-8463-15f6c2e8b9b3',
        'name': "Rogue's Passage",
        'name_normalized': "rogue's passage",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            "{T}: Add {C}.\n{4}, {T}: Target creature can't be blocked this turn."
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 18,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/8/c84f49bb-3780-4f92'
                '-8db2-b27605ceefed.jpg?1793021355'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/8/c84f49bb-3780-4f9'
                '2-8db2-b27605ceefed.jpg?1793021355'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/8/c84f49bb-3780-4'
                'f92-8db2-b27605ceefed.jpg?1793021355'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'f1ef5698-14bd-42bf-aae5-2870699e4186',
        'name': 'Sapphire Medallion',
        'name_normalized': 'sapphire medallion',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact',
        'oracle_text': 'Blue spells you cast cost {1} less to cast.',
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 351,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/7/a77850b2-6478-449e'
                '-bdb9-5b92650e3504.jpg?1783911209'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/7/a77850b2-6478-449'
                'e-bdb9-5b92650e3504.jpg?1783911209'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/7/a77850b2-6478-4'
                '49e-bdb9-5b92650e3504.jpg?1783911209'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'cb027150-848c-4a66-88ad-e20222304dd8',
        'name': 'Scalding Tarn',
        'name_normalized': 'scalding tarn',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}, Pay 1 life, Sacrifice this land: Search your library fo'
            'r an Island or Mountain card, put it onto the battlefield, then shuffle.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 50,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/7/1/71e491c5-8c07-449b'
                '-b2f1-ffa052e6d311.jpg?1783926793'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/7/1/71e491c5-8c07-449'
                'b-b2f1-ffa052e6d311.jpg?1783926793'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/7/1/71e491c5-8c07-4'
                '49b-b2f1-ffa052e6d311.jpg?1783926793'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '648bd03d-247e-4d6f-87a9-12a67688cbf5',
        'name': 'Scroll Rack',
        'name_normalized': 'scroll rack',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact',
        'oracle_text': (
            '{1}, {T}: Exile any number of cards from your hand face down'
            '. Put that many cards from the top of your library into your'
            ' hand. Then look at the exiled cards and put them on top of '
            'your library in any order.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1345,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/d/f/dfaaa58d-89bb-4cb3'
                '-96a6-b480e6f6954e.jpg?1783928747'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/d/f/dfaaa58d-89bb-4cb'
                '3-96a6-b480e6f6954e.jpg?1783928747'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/d/f/dfaaa58d-89bb-4'
                'cb3-96a6-b480e6f6954e.jpg?1783928747'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c8d95ca8-7d12-4072-aeaf-e20f248c7e39',
        'name': 'Scrubland',
        'name_normalized': 'scrubland',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land — Plains Swamp',
        'oracle_text': '({T}: Add {W} or {B}.)',
        'colors': [],
        'color_identity': ['B', 'W'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 370,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/d/9d471e36-a3ab-4a96'
                '-ba4b-8eca921ea37a.jpg?1783939218'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/d/9d471e36-a3ab-4a9'
                '6-ba4b-8eca921ea37a.jpg?1783939218'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/d/9d471e36-a3ab-4'
                'a96-ba4b-8eca921ea37a.jpg?1783939218'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '4a8d41fe-e04d-484b-a7d1-19be311e6ca7',
        'name': 'Sea Gate Restoration // Sea Gate, Reborn',
        'name_normalized': 'sea gate restoration // sea gate, reborn',
        'front_face_name': 'Sea Gate Restoration',
        'layout': 'modal_dfc',
        'mana_cost': '{4}{U}{U}{U}',
        'cmc': 7.0,
        'type_line': 'Sorcery // Land',
        'oracle_text': (
            'Draw cards equal to the number of cards in your hand plus on'
            'e. You have no maximum hand size for the rest of the game.\n/'
            "/\nAs this land enters, you may pay 3 life. If you don't, it "
            'enters tapped.\n{T}: Add {U}.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 663,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/9/193071fe-180b-4d35'
                '-ba78-9c16675c29fc.jpg?1783929396'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/9/193071fe-180b-4d3'
                '5-ba78-9c16675c29fc.jpg?1783929396'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/9/193071fe-180b-4'
                'd35-ba78-9c16675c29fc.jpg?1783929396'
            ),
        },
        'card_faces': [
            {
                'name': 'Sea Gate Restoration',
                'mana_cost': '{4}{U}{U}{U}',
                'type_line': 'Sorcery',
                'oracle_text': (
                    'Draw cards equal to the number of cards in your hand plus on'
                    'e. You have no maximum hand size for the rest of the game.'
                ),
                'image_uris': {
                    'small': (
                        'https://cards.scryfall.io/small/front/1/9/193071fe-180b-4d35'
                        '-ba78-9c16675c29fc.jpg?1783929396'
                    ),
                    'normal': (
                        'https://cards.scryfall.io/normal/front/1/9/193071fe-180b-4d3'
                        '5-ba78-9c16675c29fc.jpg?1783929396'
                    ),
                    'art_crop': (
                        'https://cards.scryfall.io/art_crop/front/1/9/193071fe-180b-4'
                        'd35-ba78-9c16675c29fc.jpg?1783929396'
                    ),
                },
            },
            {
                'name': 'Sea Gate, Reborn',
                'mana_cost': None,
                'type_line': 'Land',
                'oracle_text': (
                    "As this land enters, you may pay 3 life. If you don't, it en"
                    'ters tapped.\n{T}: Add {U}.'
                ),
                'image_uris': {
                    'small': (
                        'https://cards.scryfall.io/small/back/1/9/193071fe-180b-4d35-'
                        'ba78-9c16675c29fc.jpg?1783929396'
                    ),
                    'normal': (
                        'https://cards.scryfall.io/normal/back/1/9/193071fe-180b-4d35'
                        '-ba78-9c16675c29fc.jpg?1783929396'
                    ),
                    'art_crop': (
                        'https://cards.scryfall.io/art_crop/back/1/9/193071fe-180b-4d'
                        '35-ba78-9c16675c29fc.jpg?1783929396'
                    ),
                },
            },
        ],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'f9f719cb-7778-4109-bbd3-4504ee1b5f49',
        'name': 'Seafloor Oracle',
        'name_normalized': 'seafloor oracle',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}{U}',
        'cmc': 4.0,
        'type_line': 'Creature — Merfolk Wizard',
        'oracle_text': (
            'Whenever a Merfolk you control deals combat damage to a player, draw a card.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4610,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/7/a746c2ff-60f3-41c4'
                '-853d-e5159d005bea.jpg?1783913883'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/7/a746c2ff-60f3-41c'
                '4-853d-e5159d005bea.jpg?1783913883'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/7/a746c2ff-60f3-4'
                '1c4-853d-e5159d005bea.jpg?1783913883'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '79ba18fd-f184-43c1-86df-56ee18ce806c',
        'name': 'Secluded Courtyard',
        'name_normalized': 'secluded courtyard',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'As this land enters, choose a creature type.\n{T}: Add {C}.\n{'
            'T}: Add one mana of any color. Spend this mana only to cast '
            'a creature spell of the chosen type or activate an ability o'
            'f a creature source of the chosen type.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 225,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/0/c0d17d04-cf0b-4918'
                '-bfec-b34b0d98a602.jpg?1783903197'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/0/c0d17d04-cf0b-491'
                '8-bfec-b34b0d98a602.jpg?1783903197'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/0/c0d17d04-cf0b-4'
                '918-bfec-b34b0d98a602.jpg?1783903197'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '4f9942ee-d3fd-4c01-93eb-870d642ebd83',
        'name': 'See Beyond',
        'name_normalized': 'see beyond',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Sorcery',
        'oracle_text': 'Draw two cards, then shuffle a card from your hand into your library.',
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 13577,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/f/6f3b8171-8bf0-40eb'
                '-8ea1-9519b9d9425d.jpg?1783936838'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/f/6f3b8171-8bf0-40e'
                'b-8ea1-9519b9d9425d.jpg?1783936838'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/f/6f3b8171-8bf0-4'
                '0eb-8ea1-9519b9d9425d.jpg?1783936838'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '13575cf9-65c1-4861-b21e-eb2155e07766',
        'name': "Sensei's Divining Top",
        'name_normalized': "sensei's divining top",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}',
        'cmc': 1.0,
        'type_line': 'Artifact',
        'oracle_text': (
            '{1}: Look at the top three cards of your library, then put t'
            'hem back in any order.\n{T}: Draw a card, then put this artif'
            "act on top of its owner's library."
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 229,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/e/5/e5142b7a-e580-4737'
                '-a4aa-2590f6610ceb.jpg?1783921788'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/e/5/e5142b7a-e580-473'
                '7-a4aa-2590f6610ceb.jpg?1783921788'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/e/5/e5142b7a-e580-4'
                '737-a4aa-2590f6610ceb.jpg?1783921788'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '1b9f9f5b-8712-4f00-90cb-1b7b9970eccc',
        'name': "Sevinne's Reclamation",
        'name_normalized': "sevinne's reclamation",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{W}',
        'cmc': 3.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'Return target permanent card with mana value 3 or less from '
            'your graveyard to the battlefield. If this spell was cast fr'
            'om a graveyard, you may copy this spell and may choose a new'
            ' target for the copy.\nFlashback {4}{W} (You may cast this ca'
            'rd from your graveyard for its flashback cost. Then exile it.)'
        ),
        'colors': ['W'],
        'color_identity': ['W'],
        'keywords': ['Flashback'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 340,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/d/8deab1ef-4219-4767'
                '-a3c4-b61250d0ebe0.jpg?1783903800'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/d/8deab1ef-4219-476'
                '7-a3c4-b61250d0ebe0.jpg?1783903800'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/d/8deab1ef-4219-4'
                '767-a3c4-b61250d0ebe0.jpg?1783903800'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '744f79da-240f-4d14-a98c-e2796645ae88',
        'name': 'Shapers of Nature',
        'name_normalized': 'shapers of nature',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{G}{U}',
        'cmc': 3.0,
        'type_line': 'Creature — Merfolk Shaman',
        'oracle_text': (
            '{3}{G}: Put a +1/+1 counter on target creature.\n{2}{U}, Remo'
            've a +1/+1 counter from a creature you control: Draw a card.'
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 19645,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/7/a/7aa682fb-f5b6-41c1'
                '-9428-6043b0b76744.jpg?1783935710'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/7/a/7aa682fb-f5b6-41c'
                '1-9428-6043b0b76744.jpg?1783935710'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/7/a/7aa682fb-f5b6-4'
                '1c1-9428-6043b0b76744.jpg?1783935710'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '8c0520fa-276b-4d21-b4a9-dce1fce59f6b',
        'name': 'Shark Typhoon',
        'name_normalized': 'shark typhoon',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{5}{U}',
        'cmc': 6.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'Whenever you cast a noncreature spell, create an X/X blue Sh'
            "ark creature token with flying, where X is that spell's mana"
            ' value.\nCycling {X}{1}{U} ({X}{1}{U}, Discard this card: Dra'
            'w a card.)\nWhen you cycle this card, create an X/X blue Shar'
            'k creature token with flying.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Cycling'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1222,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/0/605ca3c0-7c9a-4bc1'
                '-9795-82aeb6f552ee.jpg?1789599836'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/0/605ca3c0-7c9a-4bc'
                '1-9795-82aeb6f552ee.jpg?1789599836'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/0/605ca3c0-7c9a-4'
                'bc1-9795-82aeb6f552ee.jpg?1789599836'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '8aed54cb-d1bb-45ad-adbe-38e55d84ff31',
        'name': 'Silence',
        'name_normalized': 'silence',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{W}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': "Your opponents can't cast spells this turn.",
        'colors': ['W'],
        'color_identity': ['W'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 387,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/c/1c2b13b1-31f0-4676'
                '-88a7-53f3a190e9a2.jpg?1783939940'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/c/1c2b13b1-31f0-467'
                '6-88a7-53f3a190e9a2.jpg?1783939940'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/c/1c2b13b1-31f0-4'
                '676-88a7-53f3a190e9a2.jpg?1783939940'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '66e8f7f8-3a6d-46ba-837c-b9713ddf7f40',
        'name': 'Silver Myr',
        'name_normalized': 'silver myr',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact Creature — Myr',
        'oracle_text': '{T}: Add {U}.',
        'colors': [],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1243,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/3/e/3ebcc053-21c6-4708'
                '-b9fc-532e3749962f.jpg?1783923938'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/3/e/3ebcc053-21c6-470'
                '8-b9fc-532e3749962f.jpg?1783923938'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/3/e/3ebcc053-21c6-4'
                '708-b9fc-532e3749962f.jpg?1783923938'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '44e0ffa3-8915-4c1f-8f1a-4aeea1365f07',
        'name': 'Simian Spirit Guide',
        'name_normalized': 'simian spirit guide',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{R}',
        'cmc': 3.0,
        'type_line': 'Creature — Ape Spirit',
        'oracle_text': 'Exile this card from your hand: Add {R}.',
        'colors': ['R'],
        'color_identity': ['R'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 437,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/e/0e57335d-4066-4d73'
                '-83cd-67a215e01a4e.jpg?1783927787'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/e/0e57335d-4066-4d7'
                '3-83cd-67a215e01a4e.jpg?1783927787'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/e/0e57335d-4066-4'
                'd73-83cd-67a215e01a4e.jpg?1783927787'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': '57c1a98e-c4fb-4144-9e3e-d0fe6789ba26',
        'name': 'Simic Ascendancy',
        'name_normalized': 'simic ascendancy',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{G}{U}',
        'cmc': 2.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            '{1}{G}{U}: Put a +1/+1 counter on target creature you contro'
            'l.\nWhenever one or more +1/+1 counters are put on a creature'
            ' you control, put that many growth counters on this enchantm'
            'ent.\nAt the beginning of your upkeep, if this enchantment ha'
            's twenty or more growth counters on it, you win the game.'
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1335,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/e/fec1ffcd-84d3-44b3'
                '-b1d5-b33a4fee348a.jpg?1783913844'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/e/fec1ffcd-84d3-44b'
                '3-b1d5-b33a4fee348a.jpg?1783913844'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/e/fec1ffcd-84d3-4'
                '4b3-b1d5-b33a4fee348a.jpg?1783913844'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '046f5783-cc7b-416a-8cf6-2bcef9c2cc1a',
        'name': 'Simic Growth Chamber',
        'name_normalized': 'simic growth chamber',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'This land enters tapped.\nWhen this land enters, return a lan'
            "d you control to its owner's hand.\n{T}: Add {G}{U}."
        ),
        'colors': [],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 334,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/2/1/212d97c5-c144-483b'
                '-b42e-00623477e928.jpg?1783909568'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/2/1/212d97c5-c144-483'
                'b-b42e-00623477e928.jpg?1783909568'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/2/1/212d97c5-c144-4'
                '83b-b42e-00623477e928.jpg?1783909568'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '44503105-3e13-408d-a44f-37d503c61d72',
        'name': 'Simic Signet',
        'name_normalized': 'simic signet',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact',
        'oracle_text': '{1}, {T}: Add {G}{U}.',
        'colors': [],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 665,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/f/bf222c78-f12e-4857'
                '-93da-fade99c740b8.jpg?1783909583'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/f/bf222c78-f12e-485'
                '7-93da-fade99c740b8.jpg?1783909583'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/f/bf222c78-f12e-4'
                '857-93da-fade99c740b8.jpg?1783909583'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '7df43670-c948-464d-9bb9-db672e755f0c',
        'name': 'Singer of Swift Rivers',
        'name_normalized': 'singer of swift rivers',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{G}{U}',
        'cmc': 3.0,
        'type_line': 'Creature — Merfolk Shaman',
        'oracle_text': (
            'Flash\nWhen this creature enters, put a shield counter on ano'
            'ther target creature you control. (If it would be dealt dama'
            'ge or destroyed, remove a shield counter from it instead.)\nY'
            'ou may cast Merfolk spells as though they had flash.'
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': ['Flash'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 6287,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/3/43208437-9341-4bea'
                '-a1e0-556d9a5cb25b.jpg?1783913905'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/3/43208437-9341-4be'
                'a-a1e0-556d9a5cb25b.jpg?1783913905'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/3/43208437-9341-4'
                'bea-a1e0-556d9a5cb25b.jpg?1783913905'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'bcc6eece-75ea-494c-b33a-d4477d504e0b',
        'name': 'Sink into Stupor // Soporific Springs',
        'name_normalized': 'sink into stupor // soporific springs',
        'front_face_name': 'Sink into Stupor',
        'layout': 'modal_dfc',
        'mana_cost': '{1}{U}{U}',
        'cmc': 3.0,
        'type_line': 'Instant // Land',
        'oracle_text': (
            'Return target spell or nonland permanent an opponent control'
            "s to its owner's hand.\n//\nAs this land enters, you may pay 3"
            " life. If you don't, it enters tapped.\n{T}: Add {U}."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 167,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/3/5358b87a-1a29-426d'
                '-b165-40c97da2c14d.jpg?1783911236'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/3/5358b87a-1a29-426'
                'd-b165-40c97da2c14d.jpg?1783911236'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/3/5358b87a-1a29-4'
                '26d-b165-40c97da2c14d.jpg?1783911236'
            ),
        },
        'card_faces': [
            {
                'name': 'Sink into Stupor',
                'mana_cost': '{1}{U}{U}',
                'type_line': 'Instant',
                'oracle_text': (
                    'Return target spell or nonland permanent an opponent control'
                    "s to its owner's hand."
                ),
                'image_uris': {
                    'small': (
                        'https://cards.scryfall.io/small/front/5/3/5358b87a-1a29-426d'
                        '-b165-40c97da2c14d.jpg?1783911236'
                    ),
                    'normal': (
                        'https://cards.scryfall.io/normal/front/5/3/5358b87a-1a29-426'
                        'd-b165-40c97da2c14d.jpg?1783911236'
                    ),
                    'art_crop': (
                        'https://cards.scryfall.io/art_crop/front/5/3/5358b87a-1a29-4'
                        '26d-b165-40c97da2c14d.jpg?1783911236'
                    ),
                },
            },
            {
                'name': 'Soporific Springs',
                'mana_cost': None,
                'type_line': 'Land',
                'oracle_text': (
                    "As this land enters, you may pay 3 life. If you don't, it en"
                    'ters tapped.\n{T}: Add {U}.'
                ),
                'image_uris': {
                    'small': (
                        'https://cards.scryfall.io/small/back/5/3/5358b87a-1a29-426d-'
                        'b165-40c97da2c14d.jpg?1783911236'
                    ),
                    'normal': (
                        'https://cards.scryfall.io/normal/back/5/3/5358b87a-1a29-426d'
                        '-b165-40c97da2c14d.jpg?1783911236'
                    ),
                    'art_crop': (
                        'https://cards.scryfall.io/art_crop/back/5/3/5358b87a-1a29-42'
                        '6d-b165-40c97da2c14d.jpg?1783911236'
                    ),
                },
            },
        ],
        'oracle_tags': [],
    },
    {
        'oracle_id': '2224b6e0-c5ff-45d0-84e3-83758c5fc99f',
        'name': 'Sky Diamond',
        'name_normalized': 'sky diamond',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact',
        'oracle_text': (
            'This artifact enters tapped.\n{T}: Add {U}.'
        ),
        'colors': [],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 839,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/d/4/d47abfb2-9bcf-485c'
                '-9bd4-2c09b714eb32.jpg?1783922666'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/d/4/d47abfb2-9bcf-485'
                'c-9bd4-2c09b714eb32.jpg?1783922666'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/d/4/d47abfb2-9bcf-4'
                '85c-9bd4-2c09b714eb32.jpg?1783922666'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '153376c9-dffd-458c-8ce3-a4c8269bc4e9',
        'name': 'Smothering Tithe',
        'name_normalized': 'smothering tithe',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}{W}',
        'cmc': 4.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'Whenever an opponent draws a card, that player may pay {2}. '
            "If the player doesn't, you create a Treasure token. (It's an"
            ' artifact with "{T}, Sacrifice this token: Add one mana of any color.")'
        ),
        'colors': ['W'],
        'color_identity': ['W'],
        'keywords': ['Treasure'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 69,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/6/861b5889-0183-4bee'
                '-afeb-a4b2aa700a8e.jpg?1797249405'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/6/861b5889-0183-4be'
                'e-afeb-a4b2aa700a8e.jpg?1797249405'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/6/861b5889-0183-4'
                'bee-afeb-a4b2aa700a8e.jpg?1797249405'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '6ad8011d-3471-4369-9d68-b264cc027487',
        'name': 'Sol Ring',
        'name_normalized': 'sol ring',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}',
        'cmc': 1.0,
        'type_line': 'Artifact',
        'oracle_text': '{T}: Add {C}{C}.',
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/c/fc817e07-c1f3-469f'
                '-9cf7-0945dea7400f.jpg?1793021181'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/c/fc817e07-c1f3-469'
                'f-9cf7-0945dea7400f.jpg?1793021181'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/c/fc817e07-c1f3-4'
                '69f-9cf7-0945dea7400f.jpg?1793021181'
            ),
        },
        'card_faces': [],
        'oracle_tags': ['fast-mana', 'ramp'],
    },
    {
        'oracle_id': '516101be-be39-4d84-8fee-d8a79930dd0a',
        'name': 'Sphinx of the Second Sun',
        'name_normalized': 'sphinx of the second sun',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{6}{U}{U}',
        'cmc': 8.0,
        'type_line': 'Creature — Sphinx',
        'oracle_text': (
            'Flying\nAt the beginning of each of your postcombat main phas'
            'es, there is an additional beginning phase after this phase.'
            ' (The beginning phase includes the untap, upkeep, and draw steps.)'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Flying'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 2270,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/e/be2d74cd-76fb-4bca'
                '-99b5-07749aef4d06.jpg?1783913012'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/e/be2d74cd-76fb-4bc'
                'a-99b5-07749aef4d06.jpg?1783913012'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/e/be2d74cd-76fb-4'
                'bca-99b5-07749aef4d06.jpg?1783913012'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '9eaadbbc-818b-4c21-9d4b-1bba48504d38',
        'name': 'Springjack Pasture',
        'name_normalized': 'springjack pasture',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}: Add {C}.\n{4}, {T}: Create a 0/1 white Goat creature tok'
            'en.\n{T}, Sacrifice X Goats: Add X mana of any one color. You gain X life.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 12761,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/3/035438b1-f794-41e5'
                '-9e2b-bc5136766cd5.jpg?1783939621'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/3/035438b1-f794-41e'
                '5-9e2b-bc5136766cd5.jpg?1783939621'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/3/035438b1-f794-4'
                '1e5-9e2b-bc5136766cd5.jpg?1783939621'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '17039058-822d-409f-938c-b727a366ba63',
        'name': 'Steam Vents',
        'name_normalized': 'steam vents',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land — Island Mountain',
        'oracle_text': (
            '({T}: Add {U} or {R}.)\nAs this land enters, you may pay 2 li'
            "fe. If you don't, it enters tapped."
        ),
        'colors': [],
        'color_identity': ['R', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 62,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/8/a83903c7-fd51-4526'
                '-aed2-359e946fea36.jpg?1784036844'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/8/a83903c7-fd51-452'
                '6-aed2-359e946fea36.jpg?1784036844'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/8/a83903c7-fd51-4'
                '526-aed2-359e946fea36.jpg?1784036844'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '0d6202c7-b19c-429a-85c4-332024381dd7',
        'name': 'Stonybrook Banneret',
        'name_normalized': 'stonybrook banneret',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Creature — Merfolk Wizard',
        'oracle_text': (
            "Islandwalk (This creature can't be blocked as long as defend"
            'ing player controls an Island.)\nMerfolk spells and Wizard sp'
            'ells you cast cost {1} less to cast.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Landwalk', 'Islandwalk'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 3142,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/b/1b3bc8fd-97bd-4383'
                '-9ce4-8cfe7a6c1e62.jpg?1783913881'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/b/1b3bc8fd-97bd-438'
                '3-9ce4-8cfe7a6c1e62.jpg?1783913881'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/b/1b3bc8fd-97bd-4'
                '383-9ce4-8cfe7a6c1e62.jpg?1783913881'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '131a7475-0b9e-46eb-9ade-fef1b9820184',
        'name': 'Stormtide Leviathan',
        'name_normalized': 'stormtide leviathan',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{5}{U}{U}{U}',
        'cmc': 8.0,
        'type_line': 'Creature — Leviathan',
        'oracle_text': (
            "Islandwalk (This creature can't be blocked as long as defend"
            'ing player controls an Island.)\nAll lands are Islands in add'
            'ition to their other types.\nCreatures without flying or isla'
            "ndwalk can't attack."
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Landwalk', 'Islandwalk'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 2954,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/9/996bb4c0-dc72-4233'
                '-9f44-2e25aef71ad7.jpg?1783928715'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/9/996bb4c0-dc72-423'
                '3-9f44-2e25aef71ad7.jpg?1783928715'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/9/996bb4c0-dc72-4'
                '233-9f44-2e25aef71ad7.jpg?1783928715'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '872bebff-720d-459b-8f86-fb9129a8d1fb',
        'name': 'Svyelun of Sea and Sky',
        'name_normalized': 'svyelun of sea and sky',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}{U}',
        'cmc': 3.0,
        'type_line': 'Legendary Creature — Merfolk God',
        'oracle_text': (
            'Svyelun has indestructible as long as you control at least t'
            'wo other Merfolk.\nWhenever Svyelun attacks, draw a card.\nOth'
            'er Merfolk you control have ward {1}. (Whenever another Merf'
            'olk you control becomes the target of a spell or ability an '
            'opponent controls, counter it unless that player pays {1}.)'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 3880,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/1/01f5ab00-5305-4ac4'
                '-915d-feeb591f9389.jpg?1783913880'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/1/01f5ab00-5305-4ac'
                '4-915d-feeb591f9389.jpg?1783913880'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/1/01f5ab00-5305-4'
                'ac4-915d-feeb591f9389.jpg?1783913880'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '8ddfc283-c9b4-41a5-af88-cf0068e986cc',
        'name': 'Swan Song',
        'name_normalized': 'swan song',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Counter target enchantment, instant, or sorcery spell. Its c'
            'ontroller creates a 2/2 blue Bird creature token with flying.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 63,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/3/83d0b761-d694-4232'
                '-9f40-5bd8c82a05f1.jpg?1783906053'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/3/83d0b761-d694-423'
                '2-9f40-5bd8c82a05f1.jpg?1783906053'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/3/83d0b761-d694-4'
                '232-9f40-5bd8c82a05f1.jpg?1783906053'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c8b143ad-43ec-4e0d-a440-e348daa31391',
        'name': 'Swiftfoot Boots',
        'name_normalized': 'swiftfoot boots',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact — Equipment',
        'oracle_text': (
            "Equipped creature has hexproof and haste. (It can't be the t"
            'arget of spells or abilities your opponents control. It can '
            'attack and {T} no matter when it came under your control.)\nE'
            'quip {1} ({1}: Attach to target creature you control. Equip only as a sorcery.)'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': ['Equip'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 12,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/3/b/3b69b12e-ef29-455c'
                '-8939-eacf44c6c3f6.jpg?1793021194'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/3/b/3b69b12e-ef29-455'
                'c-8939-eacf44c6c3f6.jpg?1793021194'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/3/b/3b69b12e-ef29-4'
                '55c-8939-eacf44c6c3f6.jpg?1793021194'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'b1544f21-7e98-461b-aed5-e748b0168c52',
        'name': 'Swords to Plowshares',
        'name_normalized': 'swords to plowshares',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{W}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': 'Exile target creature. Its controller gains life equal to its power.',
        'colors': ['W'],
        'color_identity': ['W'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 11,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/7/f7e12477-d59f-442b'
                '-a678-1be746d0b7be.jpg?1789599810'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/7/f7e12477-d59f-442'
                'b-a678-1be746d0b7be.jpg?1789599810'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/7/f7e12477-d59f-4'
                '42b-a678-1be746d0b7be.jpg?1789599810'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '640a7d2c-42c4-4ea7-bd5b-72f12a65785e',
        'name': 'Synthetic Destiny',
        'name_normalized': 'synthetic destiny',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{4}{U}{U}',
        'cmc': 6.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Exile all creatures you control. At the beginning of the nex'
            't end step, reveal cards from the top of your library until '
            'you reveal that many creature cards, put all creature cards '
            'revealed this way onto the battlefield, then shuffle the res'
            't of the revealed cards into your library.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 8223,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/7/8/78ab1d69-da01-424b'
                '-9d09-ef985aef4cbd.jpg?1789599820'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/7/8/78ab1d69-da01-424'
                'b-9d09-ef985aef4cbd.jpg?1789599820'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/7/8/78ab1d69-da01-4'
                '24b-9d09-ef985aef4cbd.jpg?1789599820'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '1a85ba2b-ae10-4917-954a-7709b75a9740',
        'name': 'Tainted Pact',
        'name_normalized': 'tainted pact',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{B}',
        'cmc': 2.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Exile the top card of your library. You may put that card in'
            'to your hand unless it has the same name as another card exi'
            'led this way. Repeat this process until you put a card into '
            'your hand or you exile two cards with the same name, whichever comes first.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 920,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/5/c513f51b-a0db-4c08'
                '-8acc-1e91060b93b7.jpg?1797246712'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/5/c513f51b-a0db-4c0'
                '8-8acc-1e91060b93b7.jpg?1797246712'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/5/c513f51b-a0db-4'
                'c08-8acc-1e91060b93b7.jpg?1797246712'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '4c0a0448-b9d6-43a0-8549-64066dac63f0',
        'name': 'Talisman of Dominance',
        'name_normalized': 'talisman of dominance',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact',
        'oracle_text': (
            '{T}: Add {C}.\n{T}: Add {U} or {B}. This artifact deals 1 damage to you.'
        ),
        'colors': [],
        'color_identity': ['B', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 89,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/c/4cfcaacc-216d-4872'
                '-8a7a-27eace8039ed.jpg?1793021208'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/c/4cfcaacc-216d-487'
                '2-8a7a-27eace8039ed.jpg?1793021208'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/c/4cfcaacc-216d-4'
                '872-8a7a-27eace8039ed.jpg?1793021208'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '00e35322-1a9a-41e3-9ce1-359c8eaa3bc7',
        'name': 'Talisman of Progress',
        'name_normalized': 'talisman of progress',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact',
        'oracle_text': (
            '{T}: Add {C}.\n{T}: Add {W} or {U}. This artifact deals 1 damage to you.'
        ),
        'colors': [],
        'color_identity': ['U', 'W'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 134,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/f/5fd601c4-44a9-45d0'
                '-a2a4-03a2eca700c7.jpg?1793021219'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/f/5fd601c4-44a9-45d'
                '0-a2a4-03a2eca700c7.jpg?1793021219'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/f/5fd601c4-44a9-4'
                '5d0-a2a4-03a2eca700c7.jpg?1793021219'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '7e26f0b7-20e6-46d5-8130-d98c14d6aa29',
        'name': 'Temple of Mystery',
        'name_normalized': 'temple of mystery',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'This land enters tapped.\nWhen this land enters, scry 1. (Loo'
            'k at the top card of your library. You may put that card on '
            'the bottom.)\n{T}: Add {G} or {U}.'
        ),
        'colors': [],
        'color_identity': ['G', 'U'],
        'keywords': ['Scry'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 347,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/d/6/d6389dee-0095-4e35'
                '-98fb-ba36aec8b8c4.jpg?1793281512'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/d/6/d6389dee-0095-4e3'
                '5-98fb-ba36aec8b8c4.jpg?1793281512'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/d/6/d6389dee-0095-4'
                'e35-98fb-ba36aec8b8c4.jpg?1793281512'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '1de1b591-a73f-4974-b507-8c63e07a0868',
        'name': "Thassa's Oracle",
        'name_normalized': "thassa's oracle",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{U}{U}',
        'cmc': 2.0,
        'type_line': 'Creature — Merfolk Wizard',
        'oracle_text': (
            'When this creature enters, look at the top X cards of your l'
            'ibrary, where X is your devotion to blue. Put up to one of t'
            'hem on top of your library and the rest on the bottom of you'
            'r library in a random order. If X is greater than or equal t'
            'o the number of cards in your library, you win the game. (Ea'
            'ch {U} in the mana costs of permanents you control counts to'
            'ward your devotion to blue.)'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 464,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/7/2/726e8b29-13e9-4138'
                '-b6a9-d2a0d8188d1c.jpg?1783931575'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/7/2/726e8b29-13e9-413'
                '8-b6a9-d2a0d8188d1c.jpg?1783931575'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/7/2/726e8b29-13e9-4'
                '138-b6a9-d2a0d8188d1c.jpg?1783931575'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '3aa83ed2-f48b-4ce6-a614-2c54ddf50538',
        'name': 'The One Ring',
        'name_normalized': 'the one ring',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{4}',
        'cmc': 4.0,
        'type_line': 'Legendary Artifact',
        'oracle_text': (
            'Indestructible\nWhen The One Ring enters, if you cast it, you'
            ' gain protection from everything until your next turn.\nAt th'
            'e beginning of your upkeep, you lose 1 life for each burden '
            'counter on The One Ring.\n{T}: Put a burden counter on The On'
            'e Ring, then draw a card for each burden counter on The One Ring.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': ['Indestructible'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 97,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/d/5/d5806e68-1054-458e'
                '-866d-1f2470f682b2.jpg?1790212038'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/d/5/d5806e68-1054-458'
                'e-866d-1f2470f682b2.jpg?1790212038'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/d/5/d5806e68-1054-4'
                '58e-866d-1f2470f682b2.jpg?1790212038'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'f509ac02-f22e-4d1a-9fe1-afa96dd7806d',
        'name': 'Thieving Skydiver',
        'name_normalized': 'thieving skydiver',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Creature — Merfolk Rogue',
        'oracle_text': (
            "Kicker {X}. X can't be 0. (You may pay an additional {X} as "
            'you cast this spell.)\nFlying\nWhen this creature enters, if i'
            't was kicked, gain control of target artifact with mana valu'
            'e X or less. If that artifact is an Equipment, attach it to this creature.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Kicker', 'Flying'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 2475,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/6/06996ff1-7f57-4e73'
                '-940a-a58c4482cadd.jpg?1783911936'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/6/06996ff1-7f57-4e7'
                '3-940a-a58c4482cadd.jpg?1783911936'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/6/06996ff1-7f57-4'
                'e73-940a-a58c4482cadd.jpg?1783911936'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '49be65fd-3755-410d-b0dc-2e5861ea2552',
        'name': 'Thopter Spy Network',
        'name_normalized': 'thopter spy network',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}{U}',
        'cmc': 4.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'At the beginning of your upkeep, if you control an artifact,'
            ' create a 1/1 colorless Thopter artifact creature token with'
            ' flying.\nWhenever one or more artifact creatures you control'
            ' deal combat damage to a player, draw a card.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 921,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/a/babc5799-31f3-452e'
                '-a61d-5c11f9f81bf9.jpg?1783917163'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/a/babc5799-31f3-452'
                'e-a61d-5c11f9f81bf9.jpg?1783917163'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/a/babc5799-31f3-4'
                '52e-a61d-5c11f9f81bf9.jpg?1783917163'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '9965d9c5-2ebf-4a6c-930e-55c5890979be',
        'name': 'Thought Vessel',
        'name_normalized': 'thought vessel',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}',
        'cmc': 2.0,
        'type_line': 'Artifact',
        'oracle_text': (
            'You have no maximum hand size.\n{T}: Add {C}.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 21,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/d/f/df44b703-e025-480d'
                '-9c7b-55873407bdf4.jpg?1793111967'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/d/f/df44b703-e025-480'
                'd-9c7b-55873407bdf4.jpg?1793111967'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/d/f/df44b703-e025-4'
                '80d-9c7b-55873407bdf4.jpg?1793111967'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'a699c663-8131-4045-9265-a83e86609374',
        'name': 'Thran Dynamo',
        'name_normalized': 'thran dynamo',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{4}',
        'cmc': 4.0,
        'type_line': 'Artifact',
        'oracle_text': '{T}: Add {C}{C}{C}.',
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 194,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/7/c/7ce5f12e-fc02-42f8'
                '-a5ca-b523050d4650.jpg?1783915588'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/7/c/7ce5f12e-fc02-42f'
                '8-a5ca-b523050d4650.jpg?1783915588'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/7/c/7ce5f12e-fc02-4'
                '2f8-a5ca-b523050d4650.jpg?1783915588'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '479dd04b-0048-446a-9202-a4dc9472e5c3',
        'name': 'Tishana, Voice of Thunder',
        'name_normalized': 'tishana, voice of thunder',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{5}{G}{U}',
        'cmc': 7.0,
        'type_line': 'Legendary Creature — Merfolk Shaman',
        'oracle_text': (
            "Tishana's power and toughness are each equal to the number o"
            'f cards in your hand.\nYou have no maximum hand size.\nWhen Ti'
            'shana enters, draw a card for each creature you control.'
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 5661,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/e/5/e522b695-859e-4fba'
                '-bf8c-c415fbce13e3.jpg?1783913842'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/e/5/e522b695-859e-4fb'
                'a-bf8c-c415fbce13e3.jpg?1783913842'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/e/5/e522b695-859e-4'
                'fba-bf8c-c415fbce13e3.jpg?1783913842'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '0171861e-98d5-4e58-834f-899d8ad7acea',
        'name': 'Topography Tracker',
        'name_normalized': 'topography tracker',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{G}',
        'cmc': 3.0,
        'type_line': 'Creature — Merfolk Scout',
        'oracle_text': (
            "When this creature enters, create a Map token. (It's an arti"
            'fact with "{1}, {T}, Sacrifice this token: Target creature y'
            'ou control explores. Activate only as a sorcery.")\nIf a crea'
            'ture you control would explore, instead it explores, then it explores again.'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': ['Explore'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 6419,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/f/0f1686aa-6b34-4eb7'
                '-9811-bc1a8d8b46e9.jpg?1783913907'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/f/0f1686aa-6b34-4eb'
                '7-9811-bc1a8d8b46e9.jpg?1783913907'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/f/0f1686aa-6b34-4'
                'eb7-9811-bc1a8d8b46e9.jpg?1783913907'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '63788566-e25a-44bb-bb55-197e1b93b3e8',
        'name': 'Trading Post',
        'name_normalized': 'trading post',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{4}',
        'cmc': 4.0,
        'type_line': 'Artifact',
        'oracle_text': (
            '{1}, {T}, Discard a card: You gain 4 life.\n{1}, {T}, Pay 1 l'
            'ife: Create a 0/1 white Goat creature token.\n{1}, {T}, Sacri'
            'fice a creature: Return target artifact card from your grave'
            'yard to your hand.\n{1}, {T}, Sacrifice an artifact: Draw a card.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 2188,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/3/03499a72-e865-46ff'
                '-bcb2-75e53e4b600e.jpg?1783903208'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/3/03499a72-e865-46f'
                'f-bcb2-75e53e4b600e.jpg?1783903208'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/3/03499a72-e865-4'
                '6ff-bcb2-75e53e4b600e.jpg?1783903208'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'e3570ac7-c593-40e3-bbd6-ec3da6d8158d',
        'name': 'Training Center',
        'name_normalized': 'training center',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'This land enters tapped unless you have two or more opponent'
            's.\n{T}: Add {U} or {R}.'
        ),
        'colors': [],
        'color_identity': ['R', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 155,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/d/4d7ade96-689e-46a8'
                '-9ee3-ac1852effca6.jpg?1793112069'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/d/4d7ade96-689e-46a'
                '8-9ee3-ac1852effca6.jpg?1793112069'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/d/4d7ade96-689e-4'
                '6a8-9ee3-ac1852effca6.jpg?1793112069'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '1c70b9d8-b04e-48f8-a4e0-12ce077d22f2',
        'name': 'Tributary Instructor',
        'name_normalized': 'tributary instructor',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}{G}',
        'cmc': 4.0,
        'type_line': 'Creature — Merfolk Shaman',
        'oracle_text': (
            'Mentor (Whenever this creature attacks, put a +1/+1 counter '
            'on target attacking creature with lesser power.)\nWhenever a '
            'creature you control with a +1/+1 counter on it dies, draw a card.'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': ['Mentor'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 8734,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/f/af57728e-6f64-4df1'
                '-bdf8-55137b8d129e.jpg?1783913907'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/f/af57728e-6f64-4df'
                '1-bdf8-55137b8d129e.jpg?1783913907'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/f/af57728e-6f64-4'
                'df1-bdf8-55137b8d129e.jpg?1783913907'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '72deedab-7c17-4505-aeca-4bc8596d80a5',
        'name': 'Tribute to the World Tree',
        'name_normalized': 'tribute to the world tree',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{G}{G}{G}',
        'cmc': 3.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'Whenever a creature you control enters, draw a card if its p'
            'ower is 3 or greater. Otherwise, put two +1/+1 counters on it.'
        ),
        'colors': ['G'],
        'color_identity': ['G'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 634,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/0/c0cdeaba-fc21-44e6'
                '-bf99-aa1ff379401b.jpg?1783916960'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/0/c0cdeaba-fc21-44e'
                '6-bf99-aa1ff379401b.jpg?1783916960'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/0/c0cdeaba-fc21-4'
                '4e6-bf99-aa1ff379401b.jpg?1783916960'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '02418479-9455-417f-a6a1-004356faff37',
        'name': 'Tundra',
        'name_normalized': 'tundra',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land — Plains Island',
        'oracle_text': '({T}: Add {W} or {U}.)',
        'colors': [],
        'color_identity': ['U', 'W'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 339,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/e/f/efd35cb4-862d-4699'
                '-a197-b744989b3ceb.jpg?1783939215'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/e/f/efd35cb4-862d-469'
                '9-a197-b744989b3ceb.jpg?1783939215'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/e/f/efd35cb4-862d-4'
                '699-a197-b744989b3ceb.jpg?1783939215'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'd15642e4-e61c-4d29-af48-de837991245e',
        'name': 'Tymna the Weaver',
        'name_normalized': 'tymna the weaver',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{W}{B}',
        'cmc': 3.0,
        'type_line': 'Legendary Creature — Human Cleric',
        'oracle_text': (
            'Lifelink\nAt the beginning of each of your postcombat main ph'
            'ases, you may pay X life, where X is the number of opponents'
            ' that were dealt combat damage this turn. If you do, draw X '
            'cards.\nPartner (You can have two commanders if both have partner.)'
        ),
        'colors': ['B', 'W'],
        'color_identity': ['B', 'W'],
        'keywords': ['Lifelink', 'Partner'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4132,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/c/bc7cbe9b-324e-42b8'
                '-94e2-36e91cb32163.jpg?1783937081'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/c/bc7cbe9b-324e-42b'
                '8-94e2-36e91cb32163.jpg?1783937081'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/c/bc7cbe9b-324e-4'
                '2b8-94e2-36e91cb32163.jpg?1783937081'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'eecb3047-a563-441a-9175-200421981ac3',
        'name': 'Ugin, the Spirit Dragon',
        'name_normalized': 'ugin, the spirit dragon',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{8}',
        'cmc': 8.0,
        'type_line': 'Legendary Planeswalker — Ugin',
        'oracle_text': (
            '+2: Ugin deals 3 damage to any target.\n−X: Exile each perman'
            "ent with mana value X or less that's one or more colors.\n−10"
            ': You gain 7 life, draw seven cards, then put up to seven pe'
            'rmanent cards from your hand onto the battlefield.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1574,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/c/9c017fa9-7021-417a'
                '-9c2e-3df409644fcf.jpg?1783930748'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/c/9c017fa9-7021-417'
                'a-9c2e-3df409644fcf.jpg?1783930748'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/c/9c017fa9-7021-4'
                '17a-9c2e-3df409644fcf.jpg?1783930748'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '0bfa4512-e35a-4c93-b324-80ec659f5a97',
        'name': 'Ulamog, the Ceaseless Hunger',
        'name_normalized': 'ulamog, the ceaseless hunger',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{10}',
        'cmc': 10.0,
        'type_line': 'Legendary Creature — Eldrazi',
        'oracle_text': (
            'When you cast this spell, exile two target permanents.\nIndes'
            'tructible\nWhenever Ulamog attacks, defending player exiles t'
            'he top twenty cards of their library.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': ['Indestructible'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1330,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/7/c74ae706-b3b3-4097'
                '-a387-6f6c38a9b603.jpg?1783915730'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/7/c74ae706-b3b3-409'
                '7-a387-6f6c38a9b603.jpg?1783915730'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/7/c74ae706-b3b3-4'
                '097-a387-6f6c38a9b603.jpg?1783915730'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '584b15f2-6ae9-413a-8b8d-9244dbea4878',
        'name': 'Unclaimed Territory',
        'name_normalized': 'unclaimed territory',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'As this land enters, choose a creature type.\n{T}: Add {C}.\n{'
            'T}: Add one mana of any color. Spend this mana only to cast '
            'a creature spell of the chosen type.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 254,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/d/3/d3782952-3839-4a94'
                '-95bc-716611d3ece6.jpg?1783903190'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/d/3/d3782952-3839-4a9'
                '4-95bc-716611d3ece6.jpg?1783903190'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/d/3/d3782952-3839-4'
                'a94-95bc-716611d3ece6.jpg?1783903190'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '4b22be3a-8ce1-47d1-b82e-6c3ccfb0548b',
        'name': 'Underground Sea',
        'name_normalized': 'underground sea',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land — Island Swamp',
        'oracle_text': '({T}: Add {U} or {B}.)',
        'colors': [],
        'color_identity': ['B', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 296,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/2/6/26cee543-6eab-494e'
                '-a803-33a5d48d7d74.jpg?1783939214'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/2/6/26cee543-6eab-494'
                'e-a803-33a5d48d7d74.jpg?1783939214'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/2/6/26cee543-6eab-4'
                '94e-a803-33a5d48d7d74.jpg?1783939214'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '27e0948b-9916-473b-8d8c-a51bdfbc7457',
        'name': 'Underworld Breach',
        'name_normalized': 'underworld breach',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{R}',
        'cmc': 2.0,
        'type_line': 'Enchantment',
        'oracle_text': (
            'Each nonland card in your graveyard has escape. The escape c'
            "ost is equal to the card's mana cost plus exile three other "
            'cards from your graveyard. (You may cast cards from your gra'
            'veyard for their escape cost.)\nAt the beginning of the end s'
            'tep, sacrifice this enchantment.'
        ),
        'colors': ['R'],
        'color_identity': ['R'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 385,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/e/0e51d796-7279-4c06'
                '-87f0-37adbdaa41df.jpg?1783931543'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/e/0e51d796-7279-4c0'
                '6-87f0-37adbdaa41df.jpg?1783931543'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/e/0e51d796-7279-4'
                'c06-87f0-37adbdaa41df.jpg?1783931543'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '4c6a0c30-b547-4eff-8ff4-0ca25803c076',
        'name': "Urza's Saga",
        'name_normalized': "urza's saga",
        'front_face_name': None,
        'layout': 'saga',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': "Enchantment Land — Urza's Saga",
        'oracle_text': (
            '(As this Saga enters and after your draw step, add a lore co'
            'unter. Sacrifice after III.)\nI — This Saga gains "{T}: Add {'
            'C}."\nII — This Saga gains "{2}, {T}: Create a 0/0 colorless '
            "Construct artifact creature token with 'This token gets +1/+"
            '1 for each artifact you control.\'"\nIII — Search your library'
            ' for an artifact card with mana cost {0} or {1}, put it onto'
            ' the battlefield, then shuffle.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 116,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/1/c1e0f201-42cb-46a1'
                '-901a-65bb4fc18f6c.jpg?1783926791'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/1/c1e0f201-42cb-46a'
                '1-901a-65bb4fc18f6c.jpg?1783926791'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/1/c1e0f201-42cb-4'
                '6a1-901a-65bb4fc18f6c.jpg?1783926791'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'ededbdae-d9dc-4206-9335-d7158f2d7700',
        'name': 'Vampiric Tutor',
        'name_normalized': 'vampiric tutor',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{B}',
        'cmc': 1.0,
        'type_line': 'Instant',
        'oracle_text': (
            'Search your library for a card, then shuffle and put that ca'
            'rd on top. You lose 2 life.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 118,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/3/4/34a0203f-9cce-43a4'
                '-9cb7-8ce6647895cd.jpg?1796038383'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/3/4/34a0203f-9cce-43a'
                '4-9cb7-8ce6647895cd.jpg?1796038383'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/3/4/34a0203f-9cce-4'
                '3a4-9cb7-8ce6647895cd.jpg?1796038383'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '67d60b24-d429-4ded-90d9-06e49f28c396',
        'name': 'Verdant Catacombs',
        'name_normalized': 'verdant catacombs',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}, Pay 1 life, Sacrifice this land: Search your library fo'
            'r a Swamp or Forest card, put it onto the battlefield, then shuffle.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 49,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/4/94c229ea-90da-4aa0'
                '-bfda-b162fb3b5b8b.jpg?1783926791'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/4/94c229ea-90da-4aa'
                '0-bfda-b162fb3b5b8b.jpg?1783926791'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/4/94c229ea-90da-4'
                'aa0-bfda-b162fb3b5b8b.jpg?1783926791'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '33f52df8-4b44-4422-8b0a-37fead9c894b',
        'name': 'Vineglimmer Snarl',
        'name_normalized': 'vineglimmer snarl',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            'As this land enters, you may reveal a Forest or Island card '
            "from your hand. If you don't, this land enters tapped.\n{T}: Add {G} or {U}."
        ),
        'colors': [],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 554,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/c/c/cc43a85a-9b96-442b'
                '-acd1-cbf114a0543c.jpg?1793281535'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/c/c/cc43a85a-9b96-442'
                'b-acd1-cbf114a0543c.jpg?1793281535'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/c/c/cc43a85a-9b96-4'
                '42b-acd1-cbf114a0543c.jpg?1793281535'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '4246b503-0da8-4de7-9343-9dfb3c3672df',
        'name': 'Vodalian Hexcatcher',
        'name_normalized': 'vodalian hexcatcher',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{U}',
        'cmc': 2.0,
        'type_line': 'Creature — Merfolk Wizard',
        'oracle_text': (
            'Flash\nOther Merfolk you control get +1/+1.\nSacrifice a Merfo'
            'lk: Counter target noncreature spell unless its controller pays {1}.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': ['Flash'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 4678,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/4/e/4ec464dc-b1dd-4e45'
                '-b093-c3ad65a74050.jpg?1783921340'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/4/e/4ec464dc-b1dd-4e4'
                '5-b093-c3ad65a74050.jpg?1783921340'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/4/e/4ec464dc-b1dd-4'
                'e45-b093-c3ad65a74050.jpg?1783921340'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '70ac902e-1eb5-4f83-a5a6-00ac89cfe50f',
        'name': 'Void Winnower',
        'name_normalized': 'void winnower',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{9}',
        'cmc': 9.0,
        'type_line': 'Creature — Eldrazi',
        'oracle_text': (
            "Your opponents can't cast spells with even mana values. (Zer"
            "o is even.)\nYour opponents can't block with creatures with even mana values."
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1661,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/c/8cbedb0a-34ca-4d42'
                '-bb43-cbea0f3c6d02.jpg?1783938221'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/c/8cbedb0a-34ca-4d4'
                '2-bb43-cbea0f3c6d02.jpg?1783938221'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/c/8cbedb0a-34ca-4'
                'd42-bb43-cbea0f3c6d02.jpg?1783938221'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'c718911c-c955-4eb9-9e16-be4bd49a4e4e',
        'name': 'Volcanic Island',
        'name_normalized': 'volcanic island',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land — Island Mountain',
        'oracle_text': '({T}: Add {U} or {R}.)',
        'colors': [],
        'color_identity': ['R', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 329,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/2/f/2f607e7e-30c0-45e9'
                '-8f61-bf6e9fe63f2b.jpg?1783939216'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/2/f/2f607e7e-30c0-45e'
                '9-8f61-bf6e9fe63f2b.jpg?1783939216'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/2/f/2f607e7e-30c0-4'
                '5e9-8f61-bf6e9fe63f2b.jpg?1783939216'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '71c52bf5-2a5d-488e-8b15-7ef290e4b77d',
        'name': 'War Room',
        'name_normalized': 'war room',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}: Add {C}.\n{3}, {T}, Pay life equal to the number of colo'
            "rs in your commanders' color identity: Draw a card."
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 137,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/0/7/0775b4be-881c-4832'
                '-8954-d961064315b6.jpg?1783903712'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/0/7/0775b4be-881c-483'
                '2-8954-d961064315b6.jpg?1783903712'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/0/7/0775b4be-881c-4'
                '832-8954-d961064315b6.jpg?1783903712'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'fc9ec820-4245-4a96-b009-5308a818ca58',
        'name': 'Watery Grave',
        'name_normalized': 'watery grave',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land — Island Swamp',
        'oracle_text': (
            '({T}: Add {U} or {B}.)\nAs this land enters, you may pay 2 li'
            "fe. If you don't, it enters tapped."
        ),
        'colors': [],
        'color_identity': ['B', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 48,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/5/5/5525d6a6-e532-4047'
                '-9da4-bfae7927fecc.jpg?1784036860'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/5/5/5525d6a6-e532-404'
                '7-9da4-bfae7927fecc.jpg?1784036860'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/5/5/5525d6a6-e532-4'
                '047-9da4-bfae7927fecc.jpg?1784036860'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '06ef46c6-00ba-40e6-b866-d0095ab83749',
        'name': 'Wave Goodbye',
        'name_normalized': 'wave goodbye',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}{U}',
        'cmc': 4.0,
        'type_line': 'Sorcery',
        'oracle_text': "Return each creature without a +1/+1 counter on it to its owner's hand.",
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 1416,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/8/f/8fb141d9-addd-47ad'
                '-bfc1-b5b376d4c950.jpg?1783904160'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/8/f/8fb141d9-addd-47a'
                'd-bfc1-b5b376d4c950.jpg?1783904160'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/8/f/8fb141d9-addd-4'
                '7ad-bfc1-b5b376d4c950.jpg?1783904160'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '31f15274-301b-47c5-ba19-0ced04520878',
        'name': "Wayfarer's Bauble",
        'name_normalized': "wayfarer's bauble",
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}',
        'cmc': 1.0,
        'type_line': 'Artifact',
        'oracle_text': (
            '{2}, {T}, Sacrifice this artifact: Search your library for a'
            ' basic land card, put that card onto the battlefield tapped, then shuffle.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 130,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/7/c/7ccf086d-6ea2-4222'
                '-a7c1-325c22587ed6.jpg?1793021232'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/7/c/7ccf086d-6ea2-422'
                '2-a7c1-325c22587ed6.jpg?1793021232'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/7/c/7ccf086d-6ea2-4'
                '222-a7c1-325c22587ed6.jpg?1793021232'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'a8abd966-de7b-46a3-8ac7-8747ab35653a',
        'name': 'Wheel of Fortune',
        'name_normalized': 'wheel of fortune',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{R}',
        'cmc': 3.0,
        'type_line': 'Sorcery',
        'oracle_text': 'Each player discards their hand, then draws seven cards.',
        'colors': ['R'],
        'color_identity': ['R'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 582,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/2/5/2597050f-6b1b-474e'
                '-aa16-33fd154628ca.jpg?1783939263'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/2/5/2597050f-6b1b-474'
                'e-aa16-33fd154628ca.jpg?1783939263'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/2/5/2597050f-6b1b-4'
                '74e-aa16-33fd154628ca.jpg?1783939263'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '08becc07-28bc-4a2f-a6b0-28a2998d2f50',
        'name': 'Windfall',
        'name_normalized': 'windfall',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{U}',
        'cmc': 3.0,
        'type_line': 'Sorcery',
        'oracle_text': (
            'Each player discards their hand, then draws cards equal to t'
            'he greatest number of cards a player discarded this way.'
        ),
        'colors': ['U'],
        'color_identity': ['U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 164,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/c/9ce7113b-08f7-4584'
                '-b65f-a7b5caa90c2f.jpg?1783911933'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/c/9ce7113b-08f7-458'
                '4-b65f-a7b5caa90c2f.jpg?1783911933'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/c/9ce7113b-08f7-4'
                '584-b65f-a7b5caa90c2f.jpg?1783911933'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '29737a60-3ebd-40d9-b935-c4f54b90d45d',
        'name': 'Windswept Heath',
        'name_normalized': 'windswept heath',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}, Pay 1 life, Sacrifice this land: Search your library fo'
            'r a Forest or Plains card, put it onto the battlefield, then shuffle.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 44,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/b/d/bd1d13f7-fd38-4f0b'
                '-a8e0-1eac78668117.jpg?1783911233'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/b/d/bd1d13f7-fd38-4f0'
                'b-a8e0-1eac78668117.jpg?1783911233'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/b/d/bd1d13f7-fd38-4'
                'f0b-a8e0-1eac78668117.jpg?1783911233'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '81c70ae7-3c18-4c9b-8505-e4db9e0e6518',
        'name': 'Wishclaw Talisman',
        'name_normalized': 'wishclaw talisman',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{1}{B}',
        'cmc': 2.0,
        'type_line': 'Artifact',
        'oracle_text': (
            'This artifact enters with three wish counters on it.\n{1}, {T'
            '}, Remove a wish counter from this artifact: Search your lib'
            'rary for a card, put it into your hand, then shuffle. An opp'
            'onent gains control of this artifact. Activate only during your turn.'
        ),
        'colors': ['B'],
        'color_identity': ['B'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 530,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/6/9/69d0f5bd-ccea-49b2'
                '-bd79-ad5e4d850cf5.jpg?1783908926'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/6/9/69d0f5bd-ccea-49b'
                '2-bd79-ad5e4d850cf5.jpg?1783908926'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/6/9/69d0f5bd-ccea-4'
                '9b2-bd79-ad5e4d850cf5.jpg?1783908926'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': 'b166b670-febc-4821-855e-f8d465644c03',
        'name': 'Worn Powerstone',
        'name_normalized': 'worn powerstone',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{3}',
        'cmc': 3.0,
        'type_line': 'Artifact',
        'oracle_text': (
            'This artifact enters tapped.\n{T}: Add {C}{C}.'
        ),
        'colors': [],
        'color_identity': [],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 572,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/a/c/ace686ad-9e3f-41b3'
                '-b8eb-d1b6d45eb4e1.jpg?1783911207'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/a/c/ace686ad-9e3f-41b'
                '3-b8eb-d1b6d45eb4e1.jpg?1783911207'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/a/c/ace686ad-9e3f-4'
                '1b3-b8eb-d1b6d45eb4e1.jpg?1783911207'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '2c0fc559-857f-4239-97fa-379ced3dfc1f',
        'name': 'Xolatoyac, the Smiling Flood',
        'name_normalized': 'xolatoyac, the smiling flood',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{4}{G}{U}',
        'cmc': 6.0,
        'type_line': 'Legendary Creature — Salamander Serpent',
        'oracle_text': (
            'Whenever Xolatoyac enters or attacks, put a flood counter on'
            ' target land. That land is an Island in addition to its othe'
            'r types for as long as it has a flood counter on it.\nAt the '
            'beginning of your end step, untap each permanent you control'
            ' with a counter on it.'
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 5280,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/1/4/1444a798-4e94-4bcc'
                '-b16a-0f20334f2550.jpg?1783913936'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/1/4/1444a798-4e94-4bc'
                'c-b16a-0f20334f2550.jpg?1783913936'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/1/4/1444a798-4e94-4'
                'bcc-b16a-0f20334f2550.jpg?1783913936'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '40b36bc6-c185-4bda-99e7-0118953c2c97',
        'name': 'Yavimaya Coast',
        'name_normalized': 'yavimaya coast',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': None,
        'cmc': 0.0,
        'type_line': 'Land',
        'oracle_text': (
            '{T}: Add {C}.\n{T}: Add {G} or {U}. This land deals 1 damage to you.'
        ),
        'colors': [],
        'color_identity': ['G', 'U'],
        'keywords': [],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 140,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/f/4/f4c1500b-1f4c-4d33'
                '-810c-25e3bb0a4666.jpg?1783903712'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/f/4/f4c1500b-1f4c-4d3'
                '3-810c-25e3bb0a4666.jpg?1783903712'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/f/4/f4c1500b-1f4c-4'
                'd33-810c-25e3bb0a4666.jpg?1783903712'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
    {
        'oracle_id': '04260930-ff38-4b35-9ec4-e89196a4f2c7',
        'name': 'Zegana, Utopian Speaker',
        'name_normalized': 'zegana, utopian speaker',
        'front_face_name': None,
        'layout': 'normal',
        'mana_cost': '{2}{G}{U}',
        'cmc': 4.0,
        'type_line': 'Legendary Creature — Merfolk Wizard',
        'oracle_text': (
            'When Zegana enters, if you control another creature with a +'
            '1/+1 counter on it, draw a card.\n{4}{G}{U}: Adapt 4. (If thi'
            's creature has no +1/+1 counters on it, put four +1/+1 count'
            'ers on it.)\nEach creature you control with a +1/+1 counter on it has trample.'
        ),
        'colors': ['G', 'U'],
        'color_identity': ['G', 'U'],
        'keywords': ['Adapt'],
        'legalities': {
            'commander': 'legal',
        },
        'edhrec_rank': 5642,
        'prices': {},
        'image_uris': {
            'small': (
                'https://cards.scryfall.io/small/front/9/3/93800249-4fcd-47ec'
                '-92f9-58f875cb6f00.jpg?1783913842'
            ),
            'normal': (
                'https://cards.scryfall.io/normal/front/9/3/93800249-4fcd-47e'
                'c-92f9-58f875cb6f00.jpg?1783913842'
            ),
            'art_crop': (
                'https://cards.scryfall.io/art_crop/front/9/3/93800249-4fcd-4'
                '7ec-92f9-58f875cb6f00.jpg?1783913842'
            ),
        },
        'card_faces': [],
        'oracle_tags': [],
    },
)

@lru_cache(maxsize=1)
def get_sample_card_records() -> tuple[CardRecord, ...]:
    """Return validated Scryfall CardRecord instances for all curated sample decks."""
    return tuple(CardRecord(**item) for item in _SAMPLE_CARD_DICTS)


@lru_cache(maxsize=1)
def get_sample_card_catalog() -> InMemoryCardCatalog:
    """Return an offline InMemoryCardCatalog seeded with authentic sample card metadata."""
    return InMemoryCardCatalog(get_sample_card_records())


def get_sample_deck(sample_id: str) -> SampleDeckSpec | None:
    """Look up a preloaded sample deck specification by ID."""
    return _SAMPLE_DECK_BY_ID.get(sample_id)


def list_sample_decks() -> list[SampleDeckSummary]:
    """Return UI summaries for all curated sample decks."""
    return [spec.to_summary() for spec in SAMPLE_DECKS]


@router.get("/samples", response_model=SampleDeckListResponse)
def get_samples() -> SampleDeckListResponse:
    """List preloaded sample Commander decks for zero-DB instant exploration."""
    return SampleDeckListResponse(samples=list_sample_decks())
