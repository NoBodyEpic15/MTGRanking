"""Scryfall Tagger oracle tag hierarchy expansion and canonical role mapping."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

CANONICAL_TAG_ALIASES: dict[str, tuple[str, ...]] = {
    "mana-rock": ("ramp",),
    "mana-dork": ("ramp",),
    "mana-dork-egg": ("ramp",),
    "ritual": ("ramp",),
    "draw-engine": ("draw",),
    "draw-to-seven": ("draw",),
    "hatebear": ("stax",),
    "tax": ("stax",),
    "tax-attack": ("stax",),
    "tax-block": ("stax",),
    "prison": ("stax",),
    "rule-of-law": ("stax",),
    "sweeper-land": ("mass-land-denial",),
    "armageddon": ("mass-land-denial",),
    "free-sacrifice-outlet": ("sacrifice-outlet",),
    "repeatable-token-generator": ("token-generator",),
    "creates-token-of-a-card": ("token-generator",),
    "creates-oracle-token": ("token-generator",),
    "token-doubler": ("token-generator",),
    "library-manipulation": ("topdeck-manipulation",),
    "brainstorm": ("topdeck-manipulation",),
    "mill-self": ("self-mill",),
    "cost-reducer": ("cost-reduction",),
    "counterspell-free": ("free-spell",),
    "cycle-c20-free-spell": ("free-spell",),
}

KNOWN_FAST_MANA_NAMES: frozenset[str] = frozenset(
    {
        "Ancient Tomb",
        "Cabal Ritual",
        "Chrome Mox",
        "Dark Ritual",
        "Elvish Spirit Guide",
        "Gaea's Cradle",
        "Gemstone Caverns",
        "Grim Monolith",
        "Jeska's Will",
        "Jeweled Lotus",
        "Lion's Eye Diamond",
        "Lotus Petal",
        "Mana Crypt",
        "Mana Vault",
        "Mishra's Workshop",
        "Mox Amber",
        "Mox Diamond",
        "Mox Opal",
        "Rite of Flame",
        "Serra's Sanctum",
        "Simian Spirit Guide",
        "Sol Ring",
    }
)

_TYPE_WORD_RE = re.compile(r"[a-z]+")


@dataclass(slots=True)
class TagDefinition:
    """Metadata for a single Scryfall Tagger oracle tag."""

    tag_id: str
    slug: str
    label: str
    description: str | None = None
    parent_ids: list[str] = field(default_factory=list)
    child_ids: list[str] = field(default_factory=list)
    aliases: list[str] = field(default_factory=list)


class TagHierarchy:
    """In-memory index of Scryfall oracle tags supporting upward parent traversal."""

    def __init__(self) -> None:
        self.definitions: dict[str, TagDefinition] = {}
        self.oracle_to_tag_ids: dict[str, set[str]] = {}
        self._ancestor_cache: dict[str, frozenset[str]] = {}

    def add_tag_object(self, raw_tag: dict[str, Any]) -> None:
        """Register one tag entry from Scryfall's `oracle_tags` bulk export."""
        tag_type = raw_tag.get("type")
        if tag_type is not None and tag_type != "oracle":
            return

        tag_id = raw_tag.get("id")
        slug = raw_tag.get("slug")
        if not isinstance(tag_id, str) or not tag_id or not isinstance(slug, str) or not slug:
            return

        label = str(raw_tag.get("label") or slug)
        description = raw_tag.get("description")
        parent_ids = [str(p) for p in (raw_tag.get("parent_ids") or []) if p]
        child_ids = [str(c) for c in (raw_tag.get("child_ids") or []) if c]
        aliases = [str(a) for a in (raw_tag.get("aliases") or []) if a]

        self.definitions[tag_id] = TagDefinition(
            tag_id=tag_id,
            slug=slug,
            label=label,
            description=str(description) if description is not None else None,
            parent_ids=parent_ids,
            child_ids=child_ids,
            aliases=aliases,
        )
        # Invalidate cache if definitions evolve incrementally.
        self._ancestor_cache.clear()

        for tagging in raw_tag.get("taggings") or []:
            if not isinstance(tagging, dict):
                continue
            oracle_id = tagging.get("oracle_id")
            if isinstance(oracle_id, str) and oracle_id:
                self.oracle_to_tag_ids.setdefault(oracle_id, set()).add(tag_id)

    def ancestor_slugs(self, tag_id: str) -> frozenset[str]:
        """Return the tag's own slug plus all ancestor tag slugs, cycle-safely."""
        if tag_id in self._ancestor_cache:
            return self._ancestor_cache[tag_id]

        collected: set[str] = set()
        visiting: set[str] = set()

        def _dfs(current_id: str) -> None:
            if current_id in visiting:
                return
            if current_id in self._ancestor_cache:
                collected.update(self._ancestor_cache[current_id])
                return
            defn = self.definitions.get(current_id)
            if defn is None:
                return
            visiting.add(current_id)
            collected.add(defn.slug)
            for parent_id in defn.parent_ids:
                _dfs(parent_id)
            visiting.remove(current_id)

        _dfs(tag_id)
        frozen = frozenset(collected)
        self._ancestor_cache[tag_id] = frozen
        return frozen

    def tags_for_oracle_id(self, oracle_id: str) -> list[str]:
        """Return sorted unique oracle tag slugs (including ancestor tags) for a card."""
        direct_ids = self.oracle_to_tag_ids.get(oracle_id)
        if not direct_ids:
            return []

        slugs: set[str] = set()
        for tag_id in direct_ids:
            slugs.update(self.ancestor_slugs(tag_id))
        return sorted(slugs)


def _is_land_card(card: dict[str, Any]) -> bool:
    type_line = str(card.get("type_line") or "").lower()
    if not type_line:
        return False
    # Check primary card types on each face before the subtype dash.
    for face_part in type_line.split("//"):
        supertypes_and_types = face_part.split("—", 1)[0]
        if "land" in _TYPE_WORD_RE.findall(supertypes_and_types):
            return True
    return False


def apply_canonical_role_tags(tags: Iterable[str], card: dict[str, Any]) -> list[str]:
    """Augment Scryfall Tagger slugs with MTGRanking canonical role tags."""
    expanded: set[str] = {str(t).strip() for t in tags if str(t).strip()}

    for tag in list(expanded):
        aliases = CANONICAL_TAG_ALIASES.get(tag)
        if aliases:
            expanded.update(aliases)

    name = str(card.get("name") or "")
    front_name = str(card.get("front_face_name") or "")
    cmc = float(card.get("cmc") or 0.0)
    is_land = _is_land_card(card)

    is_known_fast_mana = name in KNOWN_FAST_MANA_NAMES or front_name in KNOWN_FAST_MANA_NAMES
    is_zero_cmc_ramp = (
        not is_land and cmc == 0.0 and bool(expanded & {"ramp", "mana-rock", "ritual"})
    )
    is_cheap_ritual = not is_land and cmc <= 1.0 and "ritual" in expanded

    if is_known_fast_mana or is_zero_cmc_ramp or is_cheap_ritual:
        expanded.add("fast-mana")
        expanded.add("ramp")

    return sorted(expanded)
