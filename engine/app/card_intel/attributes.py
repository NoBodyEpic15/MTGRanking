"""Conservative front-face attributes for inspection. No game-state inference."""

import re
from typing import Literal

from pydantic import BaseModel, Field

Timing = Literal["instant_speed", "sorcery_speed", "triggered", "static", "mixed"]
BASIC = {"plains": "W", "island": "U", "swamp": "B", "mountain": "R", "forest": "G"}
CONDITIONS = re.compile(
    r"\b(?:only once each turn|only once each game|only once per turn|once each turn|"
    r"only during [^.,;\n]+|only as a sorcery|only if [^.,;\n]+|"
    r"during (?:your turn|combat)|at the beginning of combat on your turn|"
    r"non-aura|non-equipment|nontoken|nonland|another target|"
    r"mana value (?:\d+|x) or (?:greater|less)|"
    r"in your commander['’]s color identity|that a land an opponent controls could produce|"
    r"spend this mana only [^.;\n]+|this ability triggers only once each turn)\b",
    re.I,
)
MANA = re.compile(r"(?:^|: |, |\. |you may |you )add ((?:\{[wubrgc]\}(?:,? (?:or )?)?)+)", re.I)
ANY_COLOR = re.compile(
    r"(?:^|: |, |\. |you may |you )add (?:one|two|three|x) mana "
    r"(?:of any (?:one )?color|in any combination of colors)(?=[.,]|$)",
    re.I,
)
TRIGGER = re.compile(r"^(?:when|whenever|at the beginning of|at the end of)\b", re.I)
ACTIVATION = re.compile(
    r"^(?:\{|pay |sacrifice |discard |remove |tap |exile |return |untap |mill |"
    r"\+?\d+:|[−-]\d+:)",
    re.I,
)
STATIC = re.compile(
    r"^(?:flying|vigilance|haste|trample|lifelink|deathtouch|reach|first strike|"
    r"double strike|indestructible|hexproof|menace|defender)(?:, |$)",
    re.I,
)


class Attributes(BaseModel):
    colors_produced: list[str] = Field(default_factory=list)
    activation_speed: Timing | None = None
    summoning_sick_relevant: bool | None = None
    conditions: list[str] = Field(default_factory=list)


def attributes(line: str, text: str) -> Attributes:
    types, _, subtypes = line.lower().partition("—")
    words = set(types.split())
    mana = set()
    speeds: set[Timing] = set()
    conditions = {}
    if "land" in words:
        mana.update(BASIC[sub] for sub in subtypes.split() if sub in BASIC)
    tap_cost = False
    haste = False
    for original in text.splitlines():
        # Some lands print the entire mana ability as reminder text.
        if "land" in words and original.startswith("({T}: Add ") and original.endswith(")"):
            original = original[1:-1]
        clean = re.sub(r'\([^()]*\)|"[^"]*"|“[^”]*”', "", original).strip()
        ability = clean.split(" — ", 1)[-1]
        if STATIC.match(ability) and "haste" in ability.lower().split(", "):
            haste = True
        for match in CONDITIONS.finditer(ability):
            conditions.setdefault(match[0].lower(), match[0])
        for match in MANA.finditer(ability):
            mana.update(re.findall(r"\{([WUBRGC])\}", match[1].upper()))
        if ANY_COLOR.search(ability):
            mana.update("WUBRG")
        cost, colon, _ = ability.partition(":")
        if TRIGGER.match(ability):
            speeds.add("triggered")
        elif colon and ACTIVATION.match(ability):
            if "{T}" in cost or "{Q}" in cost:
                tap_cost = True
            if re.search(r"only as a sorcery|^[+−-]?\d+:", ability, re.I):
                speeds.add("sorcery_speed")
            elif not re.search(r"activate only|activate this ability only", ability, re.I):
                speeds.add("instant_speed")
        elif STATIC.match(ability):
            speeds.add("static")
    # Only assess printed tap/untap costs. Board effects can override printed haste.
    sick = None
    if "creature" in words and tap_cost:
        sick = not haste
    return Attributes(
        colors_produced=[c for c in "WUBRGC" if c in mana],
        activation_speed="mixed" if len(speeds) > 1 else next(iter(speeds), None),
        summoning_sick_relevant=sick,
        conditions=list(conditions.values()),
    )
