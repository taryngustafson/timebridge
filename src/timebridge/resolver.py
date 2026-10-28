"""Turn what the user typed into a time zone.

Every command resolves locations through `resolve()`, so each new kind of input
(regional labels, abbreviations, cities, saved places, contacts) is added here once
and works everywhere. Version 0.1.0, stage 1 supports IANA identifiers and the
computer's own zone.
"""

from __future__ import annotations

import difflib
import functools
import zoneinfo
from dataclasses import dataclass
from datetime import tzinfo

import tzlocal

from timebridge.errors import LocalZoneError, UnknownZoneError


@dataclass(frozen=True)
class ResolvedZone:
    """A location the tool understood.

    `name` is the canonical IANA identifier (e.g. "America/Chicago").
    `source` says how it was found: "iana" or "local".
    """

    name: str
    tz: tzinfo
    source: str


def resolve(text: str) -> ResolvedZone:
    """Resolve user input to a time zone, or raise UnknownZoneError."""
    cleaned = text.strip()
    key = _iana_index().get(cleaned.casefold())
    if key is not None:
        return ResolvedZone(name=key, tz=zoneinfo.ZoneInfo(key), source="iana")
    raise UnknownZoneError(cleaned, _suggest(cleaned))


def local_zone() -> ResolvedZone:
    """The time zone this computer is set to."""
    try:
        name = tzlocal.get_localzone_name()
    except Exception as exc:  # tzlocal raises several types depending on the OS
        raise LocalZoneError(_LOCAL_HELP) from exc
    key = _iana_index().get(name.casefold()) if name else None
    if key is None:
        raise LocalZoneError(_LOCAL_HELP)
    return ResolvedZone(name=key, tz=zoneinfo.ZoneInfo(key), source="local")


_LOCAL_HELP = (
    "Couldn't determine this computer's time zone. "
    "Name one instead, for example: timebridge now America/Chicago"
)


def _is_supported_iana_key(key: str) -> bool:
    # Region-style identifiers ("Area/Location") plus UTC. The database's legacy
    # single-word names (EST, CET, Japan, GB, ...) are left out: several collide
    # with abbreviations, which get their own explicit handling.
    return "/" in key or key == "UTC"


@functools.cache
def _iana_index() -> dict[str, str]:
    """Case-insensitive lookup: casefolded identifier -> canonical spelling.

    Matching ourselves keeps behavior identical everywhere: macOS's file system
    would accept "asia/tokyo" while Linux's would reject it.
    """
    return {
        key.casefold(): key
        for key in zoneinfo.available_timezones()
        if _is_supported_iana_key(key)
    }


def _suggest(text: str, limit: int = 3) -> list[str]:
    """Close matches to offer in an error message. Never used to resolve input."""
    index = _iana_index()
    folded = text.casefold().replace(" ", "_")

    # "Tokyo" or "new york": the last part of an identifier matches exactly.
    by_city = sorted(
        key for fold, key in index.items() if fold.rsplit("/", 1)[-1] == folded
    )
    if by_city:
        return by_city[:limit]

    close = difflib.get_close_matches(folded, index.keys(), n=limit, cutoff=0.75)
    return [index[fold] for fold in close]
