"""Pure-Python normalization utilities for Scryfall Oracle Card objects."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

IMAGE_SIZES: tuple[str, ...] = ("small", "normal", "art_crop")
WUBRG_ORDER: tuple[str, ...] = ("W", "U", "B", "R", "G")
_WHITESPACE_RE = re.compile(r"\s+")


def normalize_card_name(name: str) -> str:
    """Normalize a card name for Accent/case/whitespace/smart-quote-insensitive matching."""
    text = (
        name.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )
    decomposed = unicodedata.normalize("NFKD", text)
    ascii_folded = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return _WHITESPACE_RE.sub(" ", ascii_folded).strip().lower()


def _pick_image_sizes(raw_uris: Any) -> dict[str, str]:
    if not isinstance(raw_uris, dict):
        return {}
    return {
        size: value
        for size in IMAGE_SIZES
        if isinstance((value := raw_uris.get(size)), str) and value
    }


def extract_image_uris(raw: dict[str, Any]) -> dict[str, Any]:
    """Extract small/normal/art_crop URIs, supporting both single-faced and DFC layouts."""
    top_uris = _pick_image_sizes(raw.get("image_uris"))
    if top_uris:
        return top_uris

    faces = raw.get("card_faces")
    if not isinstance(faces, list) or not faces:
        return {}

    front = _pick_image_sizes(faces[0].get("image_uris")) if isinstance(faces[0], dict) else {}
    back = (
        _pick_image_sizes(faces[1].get("image_uris"))
        if len(faces) > 1 and isinstance(faces[1], dict)
        else {}
    )

    if not front and not back:
        return {}

    result: dict[str, Any] = dict(front)
    if front:
        result["front"] = front
    if back:
        result["back"] = back
    return result


def extract_card_faces(raw: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract normalized face metadata for multi-face cards."""
    faces = raw.get("card_faces")
    if not isinstance(faces, list) or not faces:
        return []

    normalized_faces: list[dict[str, Any]] = []
    for face in faces:
        if not isinstance(face, dict):
            continue
        face_entry: dict[str, Any] = {
            "name": str(face.get("name") or "").strip(),
            "mana_cost": face.get("mana_cost") or None,
            "type_line": str(face.get("type_line") or "").strip(),
            "oracle_text": str(face.get("oracle_text") or "").strip(),
            "colors": list(face.get("colors") or []),
            "image_uris": _pick_image_sizes(face.get("image_uris")),
        }
        normalized_faces.append(face_entry)

    return normalized_faces


def _ordered_face_colors(faces: list[dict[str, Any]]) -> list[str]:
    seen: set[str] = set()
    for face in faces:
        if isinstance(face, dict):
            for color in face.get("colors") or []:
                if isinstance(color, str) and color:
                    seen.add(color)
    ordered = [c for c in WUBRG_ORDER if c in seen]
    extras = sorted(c for c in seen if c not in WUBRG_ORDER)
    return ordered + extras


def normalize_scryfall_card(
    raw: dict[str, Any],
    oracle_tags: list[str] | None = None,
) -> dict[str, Any] | None:
    """Normalize a raw Scryfall card JSON object into the PostgreSQL `cards` row shape.

    Returns ``None`` for non-oracle entries (such as ``art_series``) that lack an
    ``oracle_id`` or card ``name``.
    """
    raw_faces = raw.get("card_faces")
    faces: list[dict[str, Any]] = raw_faces if isinstance(raw_faces, list) else []

    oracle_id = raw.get("oracle_id")
    if not oracle_id and faces and isinstance(faces[0], dict):
        oracle_id = faces[0].get("oracle_id")
    if not isinstance(oracle_id, str) or not oracle_id.strip():
        return None

    name = str(raw.get("name") or "").strip()
    if not name:
        return None

    front_face_name: str | None = None
    if faces and isinstance(faces[0], dict):
        first_name = str(faces[0].get("name") or "").strip()
        if first_name and first_name != name:
            front_face_name = first_name
    elif " // " in name:
        front_face_name = name.split(" // ", 1)[0].strip() or None

    raw_mana_cost = raw.get("mana_cost")
    if isinstance(raw_mana_cost, str) and raw_mana_cost.strip():
        mana_cost: str | None = raw_mana_cost.strip()
    else:
        face_costs = [
            str(f.get("mana_cost")).strip()
            for f in faces
            if isinstance(f, dict) and isinstance(f.get("mana_cost"), str) and f.get("mana_cost")
        ]
        mana_cost = " // ".join(face_costs) if face_costs else None

    raw_type_line = str(raw.get("type_line") or "").strip()
    if raw_type_line:
        type_line = raw_type_line
    else:
        face_types = [
            str(f.get("type_line")).strip()
            for f in faces
            if isinstance(f, dict) and isinstance(f.get("type_line"), str) and f.get("type_line")
        ]
        type_line = " // ".join(face_types)

    raw_oracle_text = raw.get("oracle_text")
    if isinstance(raw_oracle_text, str) and raw_oracle_text.strip():
        oracle_text = raw_oracle_text.strip()
    else:
        face_texts = [
            str(f.get("oracle_text")).strip()
            for f in faces
            if isinstance(f, dict)
            and isinstance(f.get("oracle_text"), str)
            and f.get("oracle_text").strip()
        ]
        oracle_text = "\n//\n".join(face_texts)

    if raw.get("colors") is not None:
        colors = [str(c) for c in (raw.get("colors") or [])]
    else:
        colors = _ordered_face_colors(faces)

    raw_cmc = raw.get("cmc")
    try:
        cmc = float(raw_cmc) if raw_cmc is not None else 0.0
    except (TypeError, ValueError):
        cmc = 0.0

    raw_rank = raw.get("edhrec_rank")
    try:
        edhrec_rank = int(raw_rank) if raw_rank is not None else None
    except (TypeError, ValueError):
        edhrec_rank = None

    dedup_tags = sorted({str(t).strip() for t in (oracle_tags or []) if str(t).strip()})

    return {
        "oracle_id": oracle_id.strip(),
        "name": name,
        "name_normalized": normalize_card_name(name),
        "front_face_name": front_face_name,
        "layout": str(raw.get("layout") or "normal"),
        "mana_cost": mana_cost,
        "cmc": cmc,
        "type_line": type_line,
        "oracle_text": oracle_text,
        "colors": colors,
        "color_identity": [str(c) for c in (raw.get("color_identity") or [])],
        "keywords": [str(k) for k in (raw.get("keywords") or [])],
        "legalities": dict(raw.get("legalities") or {}),
        "edhrec_rank": edhrec_rank,
        "prices": dict(raw.get("prices") or {}),
        "image_uris": extract_image_uris(raw),
        "card_faces": extract_card_faces(raw),
        "oracle_tags": dedup_tags,
    }
