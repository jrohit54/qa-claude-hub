"""Tribe-name → slug derivation and tribe enumeration from insights.json.

`slug_for_tribe(name)` is the single source of truth for tribe filenames
(e.g., "B2C Experience Tribe" → "b2c"). Three tribes have explicit
canonical slugs; any other tribe falls back to a deterministic rule
(lowercase, strip "Experience"/"Tribe", non-alphanumerics → hyphen).

`tribes_in_insights(insights)` returns the sorted-unique list of tribe
names found among the engineers in an insights.json payload. Used by
the renderer and the comparator to drive the per-tribe rendering loop.
"""
import re


# Canonical lookups. Add to this dict (not the fallback) when a new
# tribe should have a hand-picked short slug.
_LOOKUP = {
    "B2C Experience Tribe": "b2c",
    "B2B Experience Tribe": "b2b",
    "Core Operation Services Tribe": "cos",
}


def slug_for_tribe(name: str) -> str:
    """Return the canonical slug for a tribe name.

    Explicit lookups take precedence so the well-known abbreviations
    (`b2c`, `b2b`, `cos`) are stable across runs. Anything else is
    derived: lowercase, strip the words "Experience" and "Tribe",
    collapse non-alphanumerics into hyphens.

    Empty or whitespace-only input returns "unknown" (deliberately
    non-empty so it can't break a filename).
    """
    if name in _LOOKUP:
        return _LOOKUP[name]

    if not name or not name.strip():
        return "unknown"

    s = name.lower()
    s = s.replace("experience", "").replace("tribe", "")
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = s.strip("-")
    return s or "unknown"


def tribes_in_insights(insights: dict) -> list:
    """Return the sorted, deduplicated list of tribe names found among
    engineers in an insights.json payload.

    Engineers missing a `tribe` field, or with a `None` / empty tribe,
    are skipped (they would never resolve to a meaningful per-tribe
    output anyway).
    """
    seen = set()
    for e in insights.get("engineers", []):
        t = e.get("tribe")
        if t:
            seen.add(t)
    return sorted(seen)
