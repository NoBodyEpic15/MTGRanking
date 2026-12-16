"""Conservative controller discard and payoff evidence for the strategy graph."""

import re
from collections.abc import Sequence

from app.card_intel.sacrifice import opponents_only

_AMOUNT = (
    r"(?:an? (?:(?:artifact|creature|land|nonland|noncreature) )?card|"
    r"(?:two|three|one or more|that many|x) cards|your hand)"
)
_COST = re.compile(rf"discard {_AMOUNT}(?: at random)?")
_OTHER_COST = re.compile(
    r"(?:\{[a-z0-9/]+\})+|pay [1-9]\d* life|"
    r"sacrifice this (?:artifact|creature|enchantment|land|permanent)"
)
_SAC_OR_DISCARD = (
    rf"sacrifice an? (?:artifact|creature|enchantment|land) or discard {_AMOUNT}"
)
_CAST_COST = re.compile(
    rf"as an additional cost to cast this spell, "
    rf"(?:discard {_AMOUNT}(?: at random)?|{_SAC_OR_DISCARD})\."
)
_EQUIP_COST = re.compile(rf"equip—pay \{{[0-9]+\}} or discard {_AMOUNT}\.")
_OWN_CHOICE = re.compile(rf"^you may {_SAC_OR_DISCARD}(?:[.!](?: |$)|$)")
_SHARED_ACTIVATION = re.compile(
    r"\b(?:any|each) (?:player|opponent) (?:may|can) activate\b"
)
_TRIGGER = re.compile(
    r"(?:when(?:ever)?|if) you (?:cycle or )?discard "
    r"(?:(?:a|another) card|one or more cards)"
    r"(?: for the first time each turn)?, (?P<effect>.+)"
)
_EXILE = re.compile(
    r"(?:you may )?exile (?:that card|them) from your graveyard\.(?: |$)"
)
_INLINE_ACCESS = re.compile(
    r"if you do, (?:you may (?:play|cast) (?:that card|it) (?:this turn|"
    r"until the end of your next turn)|until the end of your next turn, "
    r"you may (?:play|cast) (?:that card|it))\."
)
_LINKED_RETURN = re.compile(
    r"return all cards exiled with this (?:artifact|creature|enchantment|permanent) "
    r"to their owner's hand\."
)
_LINKED_TOKENS = re.compile(
    r"put a card exiled with this artifact into its owner's graveyard\. "
    r"if it's a land card, create a treasure token\. "
    r"if it's a nonland card, create a .+ creature token\."
)
# Retain the former resolving-effect coverage while separating it from payment.
_RESOLUTION = re.compile(r"\bdiscard (?:a|an|two|three|your hand|one or more)\b")
_ALTERNATIVE = re.compile(r"\bor (?:you )?(?:may )?discard\b")
_TOP_ACCESS = re.compile(
    r"exile the top card of your library\. "
    r"you may (?:play|cast) that card (?:this turn|until your next end step)\."
)



def discard_cost(line: str) -> bool:
    """Identify a printed controller cast or activation cost."""
    if _CAST_COST.fullmatch(line) or _EQUIP_COST.fullmatch(line):
        return True
    prefix, sep, _ = line.partition(": ")
    if not sep or _SHARED_ACTIVATION.search(line):
        return False
    costs = prefix.split(", ")
    discard = [cost for cost in costs if _COST.fullmatch(cost)]
    return len(discard) == 1 and all(
        _COST.fullmatch(cost) or _OTHER_COST.fullmatch(cost) for cost in costs
    )


def discard_effect(effect: str, line: str) -> bool:
    """Keep resolving discard separate from activation and cast costs."""
    return bool(
        not effect.startswith("ward")
        and not _SHARED_ACTIVATION.search(line)
        and (
            _OWN_CHOICE.match(effect)
            or (not _ALTERNATIVE.search(effect) and _RESOLUTION.search(effect))
        )
    )



def discard_payoff(
    line: str, face_name: str, rules: Sequence[tuple[str, str]]
) -> str | None:
    """Return additional Oracle evidence when a discard trigger is a supported payoff.

    An empty string represents a direct payoff. None represents an unsupported
    trigger or exile for which this face does not describe access or a payoff.
    """
    trigger = _TRIGGER.fullmatch(line)
    if not trigger:
        return None
    effect = trigger["effect"]
    if "instead" in effect:
        return None
    exiled = _EXILE.match(effect)
    if not exiled:
        if effect.startswith(("exile ", "you may exile ")) and not _TOP_ACCESS.fullmatch(effect):
            return None
        return ""
    if _INLINE_ACCESS.fullmatch(effect[exiled.end():]):
        return ""

    # A separate retrieval line is ambiguous when this face has multiple exile instructions.
    if sum(len(re.findall(r"\bexile\b", normalized)) for _, normalized in rules) != 1:
        return None

    short_name = re.escape(face_name.lower().replace("’", "'").split(",", 1)[0])
    death_return = re.compile(
        rf"when (?:{short_name}|this creature) dies, put the cards exiled with it "
        r"into their owner's hand\."
    )
    for original, normalized in rules:
        _, separator, body = normalized.partition(": ")
        if (
            separator
            and not opponents_only(normalized)
            and not _SHARED_ACTIVATION.search(normalized)
            and (_LINKED_RETURN.fullmatch(body) or _LINKED_TOKENS.fullmatch(body))
        ):
            return original
        if death_return.fullmatch(normalized):
            return original
    return None
