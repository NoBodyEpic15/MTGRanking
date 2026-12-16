"""Conservative front-face Oracle signals. A match describes a possibility, not a resolution."""

import re
from collections.abc import Mapping
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.card_intel.attributes import Attributes, attributes
from app.card_intel.discard import discard_cost, discard_effect, discard_payoff
from app.card_intel.knowledge import serialized_profile
from app.card_intel.requirements import (
    ACTIONS,
    EVENT_SCOPE_CHANNELS,
    REQUIREMENTS,
    demand_event_scope,
    eligible,
)
from app.card_intel.sacrifice import Sacrifice, opponents_only, review_sacrifices

Direction = Literal["provides", "uses"]


class Signal(BaseModel):
    channel: str
    direction: Direction
    evidence: str
    origin: Literal["type", "text", "keyword"]


class Profile(Attributes):
    name: str
    commander: bool
    signals: list[Signal]
    sacrifice_choices: list[Sacrifice] = Field(default_factory=list)
    unparsed_sacrifices: list[str] = Field(default_factory=list)
    back_face_signals: list[Signal] = Field(default_factory=list)


# Each expression describes an action available to the controller. Match local clauses,
# retaining the original line for auditing conditions and timing.
SUPPLY = {
    **ACTIONS,
    "foretell": r"^foretell ",
    "venture": r"venture into the dungeon|take the initiative",
    "mill_event": r"\bmills? (?:a card|one|two|three|four|five|six|x|\d+)\b",
    "exile_cast": r"exile the top [^.;]{0,60}of your library[.,] [^.;]{0,55}you may (?:play|cast)",
    "mutate": r"^mutate ",
    "cycling": r"^(?:basic land|[a-z]+)?cycling (?:\{|—)",
    "self_mill": r"\b(?:you )?mill (?:\d+|one|two|three|four|five|x|that many) cards?\b",
    "graveyard_return": r"\breturn [^.;]{0,80}from your graveyard to (?:the battlefield|your hand)",
    "counter": r"\bput [^.;]{0,45}\+1/\+1 counters? on\b",
    "extra_land": (
        r"\bplay (?:an|\w+) additional lands?\b|\bput [^.;]{0,85}land [^.;]{0,90}onto "
        r"the battlefield"
    ),
    "blink": (
        r"\bexile (?:another )?target (?:creature|nonland permanent)[^;]{0,55}(?:you "
        r"control|you own)[^;]{0,95}return (?:it|that card) to the battlefield"
    ),
    "copy_spell": r"\bcopy (?:that spell|target (?:instant|sorcery))\b",
    "treasure": r"\bcreate [^.;]{0,60}treasure tokens?\b",
}
DEMAND = {
    "defender": (
        r"creatures you control can attack as though they didn't have defender|"
        r"creatures? (?:you control )?with defender (?:you control|can attack)"
    ),
    **REQUIREMENTS,
    "foretell": r"card you foretell|whenever you foretell",
    "large_colorless": r"colorless spells you cast from your hand with mana value 7 or greater",
    "venture": r"complete a dungeon|completed a dungeon",
    "mill_event": r"cards are milled|whenever [^.]* mills one or more cards",
    "exile_cast": r"whenever you (?:play a card|cast a spell) from exile",
    "mutate": r"with mutate|whenever this creature mutates",
    "vehicle": r"vehicles you control|whenever a vehicle you control",
    "artifact_creature": r"artifact creatures you control|affinity for artifact creatures",
    "historic_3": r"historic permanent you control with mana value 3 or greater",
    "cheat_target": (
        r"reveal cards from the top of your library until you reveal a creature or "
        r"planeswalker"
    ),
    "cycling": (
        r"\byou cycle\b(?! this (?:card|creature|enchantment)\b)|cycling cost|"
        r"whenever you (?:cycle or discard|discard or cycle)"
    ),
    "draw": r"\b(?:whenever|if|when) you draw (?:your second|a card|one or more|two or more)",
    "life_gain": (
        r"whenever you gain life|life you(?:'ve| have)? gained|"
        r"if you gained [0-9]+ or more life"
    ),
    "counter": (
        r"(?:creatures? (?:you control )?with (?:a |one or more )?\+1/\+1 "
        r"counters? on)|if (?:one or more|a) \+1/\+1 counters? would be put|whenever "
        r"[^.;]{0,45}\+1/\+1 counters? (?:are|is) put"
    ),
    "graveyard_return": r"cards? (?:leave|leaves) your graveyard",
    "self_mill": (
        r"creature cards? in your graveyard|cards? (?:are|is) put into your graveyard "
        r"from your library"
    ),
    "sacrifice_creature": (
        r"whenever (?:you sacrifice (?:a|another) creature|(?:another |a )?creature "
        r"you control dies)"
    ),
    "sacrifice_artifact": r"whenever you sacrifice (?:an|another) artifact",
    "token": (
        r"(?<!creature )\btokens? you control (?:get|have|gain)|"
        r"(?<!creature )(?:tokens?|tokens? of a kind) "
        r"would be created under your control|whenever you create (?:a|one or more) tokens?"
    ),
    "creature_token": (
        r"(?:number of|for each) creature tokens? you control|"
        r"creature tokens? would be created under your control|"
        r"creature tokens? you control (?:get|have|gain)|whenever (?:a|one or more) "
        r"creature tokens? you control|populate\b"
    ),
    "artifact": (
        r"artifacts? you control (?:get|have|gain)|for each artifact you "
        r"control|whenever (?:an|another) artifact you control enters|whenever you "
        r"cast an artifact spell"
    ),
    "enchantment": (
        r"whenever (?:an|another) enchantment you control enters|whenever you cast an "
        r"enchantment spell|for each enchantment you control"
    ),
    "equipment": (
        r"aura and equipment spells|equipment (?:attached to|you control)|equipped "
        r"creatures? you control|whenever .*equipment becomes attached"
    ),
    "aura": (
        r"aura and equipment spells|auras? (?:and equipment attached to|attached "
        r"to|you control)|enchanted creatures? you control"
    ),
    "copy_spell": r"whenever you copy (?:an instant|a spell)|whenever you cast or copy an instant",
    "instant": (
        r"instant or sorcery spell you cast|cast (?:or copy )?(?:an|your first) "
        r"instant|instant (?:or sorcery )?spells you cast"
    ),
    "sorcery": (
        r"instant or sorcery spell you cast|cast (?:or copy )?(?:an instant or "
        r"sorcery|a sorcery)|sorcery spells you cast"
    ),
    "noncreature": r"cast (?:a|your first) noncreature spell|\bprowess\b",
    "x_spell": r"(?:spell|spells) with \{x\} in (?:its|their) mana cost",
}
SUPPLY_RULES = {k: re.compile(v) for k, v in SUPPLY.items()}
DEMAND_RULES = {k: re.compile(v) for k, v in DEMAND.items()}
TRIBES = {
    "elemental": "elemental",
    "phyrexian": "phyrexian",
    "lhurgoyf": "lhurgoyf",
    "elves": "elf",
    "dwarves": "dwarf",
    "wolves": "wolf",
    "faeries": "faerie",
    "allies": "ally",
    "zombies": "zombie",
    "vampires": "vampire",
    "rogues": "rogue",
    "goblins": "goblin",
    "humans": "human",
    "merfolk": "merfolk",
    "dragons": "dragon",
    "dinosaurs": "dinosaur",
    "slivers": "sliver",
    "knights": "knight",
    "pirates": "pirate",
    "wizards": "wizard",
    "warriors": "warrior",
    "spirits": "spirit",
    "angels": "angel",
    "demons": "demon",
    "cats": "cat",
    "rats": "rat",
    "birds": "bird",
    "heroes": "hero",
    "mutants": "mutant",
    "turtles": "turtle",
    "ninjas": "ninja",
    "eldrazi": "eldrazi",
    "soldiers": "soldier",
    "horrors": "horror",
    "squirrels": "squirrel",
}
TRIBE_PATTERN = re.compile(
    r"\b("
    + "|".join(sorted(set(TRIBES) | set(TRIBES.values())))
    + (
        r") (?:creatures? you control|you control|spells you cast|cards? in your "
        r"graveyard|creature spell from your graveyard)"
    )
)
TRIBAL_CONTEXT = re.compile(
    r"(?:you cast an? |attack with one or more |target attacking |if another |"
    r"return target |you may put an? )("
    + "|".join(sorted(set(TRIBES) | set(TRIBES.values())))
    + r")\b(?= spell|,| that| entered| creature card| card from your hand)"
)
OTHER = re.compile(
    r"\b(?:target (?:player|opponent)|each (?:opponent|player)|that (?:player|opponent)|"
    r"they|an opponent|opponents?) (?:may "
    r")?(?:creates?|draws?|discards?|gains?|mills?|sacrifices?|puts?|rolls?|surveils?)\b"
)
# Resource production needs a verb in the resolving instruction. A matching
# noun inside a description (e.g. "a creature with lifelink") is insufficient.
_RESOURCE_ACTIONS = {
    "draw": (
        r"draw (?:a card|(?:two|three|four|five|six|seven|eight|nine|ten|x|that many|"
        r"up to (?:two|three|x|that many)) cards?|cards equal)\b"
    ),
    "life_gain": r"gain (?:(?:\d+|x|that much) life|life equal)\b",
}
RESOURCE_RULES = {
    channel: (
        re.compile(r"(?:^|\bthen |\band )(?:you )?(?:may )?" + action),
        re.compile(r"(?:^|\b(?:and|then) )you (?:may )?" + action),
    )
    for channel, action in _RESOURCE_ACTIONS.items()
}
LIFELINK_KEYWORD = re.compile(r"^[a-z ,'-]*\blifelink\b[a-z ,'-]*$")
OWN_LIFELINK = re.compile(
    r"^(?:this creature has lifelink\b|"
    r"creatures you control (?:have|gain) (?:[a-z]+(?:, | and ))*lifelink\b)"
)
EFFECT_PREFIX = re.compile(r"^(?:[^,]*? — )?(?:when|whenever|if|at the beginning)\b[^,]*,\s*")
REPLACEMENT = re.compile(r"\bwould\b[^.]*\binstead\b")
CHOICE_ACTION = re.compile(r"\bor (?:you )?(?:may )?(?:draw|gain|put|create)\b")

TOKEN = re.compile(r"\bcreate (?!a copy of target spell)[^.;]{0,100}?\btokens?\b")


# Rooms and Aftermath spells use the split layout in Scryfall.
TWO_FACE_LAYOUTS = {"adventure", "flip", "modal_dfc", "prepare", "split", "transform"}
MANA_COST = re.compile(r"(?:\{(?:[WUBRGCSPXYZ]|[0-9]+)(?:/[WUBRGCP]){0,2}\})+")
SHARED_DRAW = re.compile(
    r"^each player (?:shuffles their hand and graveyard into their library, then )?draws "
)


def profile(data: Mapping[str, Any], commander: bool = False) -> Profile:
    # Rehydrate per call so mutations and command-zone flags never leak across decks.
    result = Profile.model_validate_json(serialized_profile(data))
    result.commander = commander
    return result


def _printed_mana_value(face: Mapping[str, Any]) -> int:
    cost = face.get("mana_cost") or ""
    if not MANA_COST.fullmatch(cost):
        return 0
    return sum(
        max(
            int(part) if part.isdigit() else int(part not in {"X", "Y", "Z"})
            for part in symbol.split("/")
        )
        for symbol in re.findall(r"\{([^}]+)\}", cost)
    )


def extract_profile(data: Mapping[str, Any]) -> Profile:
    layout = data.get("layout")
    faces = data.get("card_faces") or []
    if (
        layout not in TWO_FACE_LAYOUTS
        or len(faces) != 2
        or not all(isinstance(f, dict) and f.get("type_line") for f in faces)
    ):
        return _face(data, False)

    front, alternate = faces
    front_mv = _printed_mana_value(front) if layout == "split" else data.get("cmc")
    back_mv = front_mv if layout in {"flip", "transform"} else _printed_mana_value(alternate)
    front_profile = _face({**front, "cmc": front_mv}, False)
    front_profile.name = data.get("name") or front_profile.name
    alternate_profile = _face({**alternate, "cmc": back_mv}, False, explanatory=True)
    # The inspector retains alternate-face evidence. Strategy links use the front profile.
    front_profile.back_face_signals = alternate_profile.signals
    for color in alternate_profile.colors_produced:
        text = alternate.get("oracle_text") or ""
        front_profile.back_face_signals.append(
            Signal(
                channel=f"mana:{color}",
                direction="provides",
                evidence=text or alternate["type_line"],
                origin="text" if text else "type",
            )
        )
    return front_profile


def _face(
    data: Mapping[str, Any], commander: bool, *, explanatory: bool = False
) -> Profile:
    name = data.get("name") or data.get("input_name") or ""
    line = (data.get("type_line") or "").split("//")[0].strip()
    types, _, subtypes = line.lower().partition("—")
    words = set(types.split())
    sub = set(subtypes.split())
    found = {}
    choices, unparsed = [], []

    def add(channel, direction, evidence, origin="text"):
        key = (channel, direction)
        current = found.get(key)
        if current is not None:
            if direction != "uses" or channel not in EVENT_SCOPE_CHANNELS:
                return
            rule = DEMAND_RULES[channel]
            if (
                demand_event_scope(channel, current.evidence, rule) != "cast"
                or demand_event_scope(channel, evidence, rule) != "land-compatible"
            ):
                return
        found[key] = Signal(channel=channel, direction=direction, evidence=evidence, origin=origin)

    if "vehicle" in sub:
        add("vehicle", "provides", line, "type")
    if {"artifact", "creature"} <= words:
        add("artifact_creature", "provides", line, "type")
    cmc = float(data.get("cmc") or 0)
    for category in eligible(words, sub, cmc, len(data.get("colors") or [])):
        evidence = line
        if category.endswith("_mv4_plus"):
            evidence += f" (mana value {cmc:g})"
        elif category == "multicolored":
            evidence += " (" + ", ".join(sorted(data["colors"])) + ")"
        add(category, "provides", evidence, "type")
    if cmc >= 3 and ({"artifact", "legendary", "saga"} & (words | sub)) and "land" not in words:
        add("historic_3", "provides", line, "type")
    if cmc >= 6 and (words & {"planeswalker", "creature"}):
        add("cheat_target", "provides", line, "type")
    if cmc >= 7 and not data.get("colors") and "land" not in words:
        add("large_colorless", "provides", line, "type")
    for channel in sorted(
        (words | sub) & {"artifact", "equipment", "aura", "instant", "sorcery", "enchantment"}
    ):
        add(channel, "provides", line, "type")
    if "creature" in words:
        for t in sorted(sub & set(TRIBES.values())):
            add("kindred:" + t, "provides", line, "type")
    elif words & {"artifact", "enchantment", "instant", "sorcery", "planeswalker", "battle"}:
        add("noncreature", "provides", line, "type")
    if "{X}" in (data.get("mana_cost") or "").split("//")[0]:
        add("x_spell", "provides", data["mana_cost"].split("//")[0], "type")
    text = (data.get("oracle_text") or "").split("//")[0]
    # Exclude reminder text and quoted abilities granted to other objects.
    rules = [
        (line, re.sub(r'\([^()]*\)|"[^"]*"', "", line.lower().replace("’", "'")).strip())
        for line in text.splitlines()
    ]
    for original, lower in rules:
        if opponents_only(lower):
            # Neither the payment nor the effect belongs to this card's controller.
            review = review_sacrifices(original)
            choices.extend(review.choices)
            unparsed.extend(review.unparsed)
            continue
        if discard_cost(lower):
            add("discard", "provides", original)
        if (linked := discard_payoff(lower, name, rules)) is not None:
            add("discard", "uses", f"{original}\n{linked}" if linked else original)
        if "creature" in words and re.match(
            r"^(?:(?:flying|reach|vigilance|first strike), )*defender(?:,|$)", lower
        ):
            add("defender", "provides", original, "keyword")
        # Keyword lines may combine lifelink with other printed keywords.
        if "creature" in words and LIFELINK_KEYWORD.fullmatch(lower) and (
            lower == "lifelink" or "lifelink" in {k.lower() for k in data.get("keywords") or []}
        ):
            add("life_gain", "provides", original, "keyword")
        if "elemental permanent spells you cast" in lower:
            add("kindred:elemental", "uses", original)
        if "whenever you cast a phyrexian creature or artifact creature spell" in lower:
            add("kindred:phyrexian", "uses", original)
            add("artifact_creature", "uses", original)
        if "whenever a lhurgoyf permanent card is put into your graveyard" in lower:
            add("kindred:lhurgoyf", "uses", original)
        if "each enchantment card in your hand has miracle" in lower:
            add("enchantment", "uses", original)
        if "tap x untapped tokens you control" in lower:
            add("token", "uses", original)
        if "double the number of +1/+1 counters on target creature" in lower:
            add("counter", "uses", original)
        if "aura or equipment card" in lower or "enchanted or equipped" in lower:
            add("equipment", "uses", original)
            add("aura", "uses", original)
        if "copy target instant or sorcery spell you control" in lower:
            add("instant", "uses", original)
            add("sorcery", "uses", original)
        for noun in TRIBAL_CONTEXT.findall(lower):
            add("kindred:" + TRIBES.get(noun, noun), "uses", original)
        for match in TRIBE_PATTERN.finditer(lower):
            noun = match.group(1)
            add("kindred:" + TRIBES.get(noun, noun), "uses", original)
        if "landfall" in lower or re.search(
            (
                r"whenever (?:a|another) land (?:you control enters|enters the battlefield "
                r"under your control)"
            ),
            lower,
        ):
            add("extra_land", "uses", original)
        for channel, pattern in DEMAND_RULES.items():
            if pattern.search(lower):
                if channel == "creature_token":
                    found.pop((channel, "uses"), None)
                add(channel, "uses", original)
        if (
            re.search(
                r"when (?:this (?:creature|permanent)|"
                + re.escape(name.lower().split(",")[0])
                + r") enters",
                lower,
            )
            and "creature" in words
        ):
            add("blink", "uses", original)
        if (
            "search your library" in lower
            and "land card" in lower
            and "onto the battlefield" in lower
            and "opponent" not in lower
        ):
            add("extra_land", "provides", original)
        if SUPPLY_RULES["exile_cast"].search(lower) and not OTHER.search(lower):
            add("exile_cast", "provides", original)
        review = review_sacrifices(original)
        choices.extend(review.choices)
        unparsed.extend(review.unparsed)
        for choice in review.choices:
            # Keep shared and self-targetable actions visible in the structured profile.
            # Only explicit controller actions supply ordinary synergy links.
            if choice.actor != "controller":
                continue
            for kind in choice.kinds:
                add("sacrifice_" + kind, "provides", original)
            if "creature" in choice.kinds:
                add("creature_token", "uses", original)
            if "artifact" in choice.kinds:
                add("artifact_token", "uses", original)
                add("artifact", "uses", original)
        for sentence in re.split(r"\.\s+|; ", lower):
            if REPLACEMENT.search(sentence) or "can't " in sentence or "instead of" in sentence:
                continue
            instruction = sentence.split(":", 1)[-1].strip()
            instruction = instruction.replace("noncreature, nonland", "noncreature nonland")
            effect = EFFECT_PREFIX.sub("", instruction)
            if OWN_LIFELINK.match(effect):
                add("life_gain", "provides", original)
            if CHOICE_ACTION.search(effect):
                continue
            if explanatory and (shared := SHARED_DRAW.match(effect)):
                if RESOURCE_RULES["draw"][0].match("draw " + effect[shared.end():]):
                    add("draw", "provides", original)
            other = OTHER.search(effect)
            for channel, (implicit, explicit) in RESOURCE_RULES.items():
                if (explicit if other else implicit).search(effect):
                    add(channel, "provides", original)
            if other:
                continue
            if discard_effect(effect, lower):
                add("discard", "provides", original)
            if re.search(r"\b(?:opponent|player) (?:you choose )?(?:may )?create", effect):
                continue
            if "would create" in sentence or "would be created" in sentence:
                continue
            if "counter" in sentence and "would be put" in sentence:
                continue
            token = TOKEN.search(effect)
            if "instead" in sentence and "if " in sentence:
                token = None
            if token and not re.search(
                r"\b(?:opponent|they|that player)\b[^,]*$", effect[: token.start()]
            ):
                add("token", "provides", original)
                if "artifact creature token" in token.group():
                    add("artifact_token", "provides", original)
                    add("artifact_creature", "provides", original)
                if "creature token" in token.group():
                    add("creature_token", "provides", original)
                if re.search(
                    r"\b(?:artifact|treasure|clue|food|blood|map) tokens?\b", token.group()
                ):
                    add("artifact_token", "provides", original)
            for channel, pattern in SUPPLY_RULES.items():
                if pattern.search(effect):
                    add(channel, "provides", original)
    if "cycling" in {k.lower() for k in data.get("keywords") or []} and "//" not in name:
        add("cycling", "provides", "Cycling", "keyword")
    if ("cycling", "provides") in found:
        channels = (
            ("discard",) if re.search(r"[a-z]cycling ", text.lower()) else ("draw", "discard")
        )
        for ch in channels:
            add(ch, "provides", found["cycling", "provides"].evidence, "keyword")
    return Profile(
        name=name,
        commander=commander,
        signals=list(found.values()),
        sacrifice_choices=choices,
        unparsed_sacrifices=unparsed,
        **attributes(line, text).model_dump(),
    )
