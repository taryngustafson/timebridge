"""Turn what the user typed into a time zone.

Every command resolves locations through `resolve()`, so each new kind of input
(cities, saved places, contacts) is added here once and works everywhere. Lookup
order, first match wins:

1. the curated table in `labels.py` (regional labels, abbreviations)
2. IANA identifiers
"""

from __future__ import annotations

import difflib
import functools
import zoneinfo
from dataclasses import dataclass
from datetime import timezone, tzinfo

import tzlocal

from timebridge.errors import AmbiguousZoneError, LocalZoneError, UnknownZoneError
from timebridge.labels import (
    AMBIGUOUS_ABBREVIATIONS,
    FIXED_ABBREVIATIONS,
    REGIONAL_LABELS,
    AmbiguousAbbreviation,
    FixedAbbreviation,
    RegionalLabel,
)


@dataclass(frozen=True)
class ResolvedZone:
    """A location the tool understood.

    `name` is the canonical IANA identifier, or the abbreviation itself ("EST") when
    the input was a fixed abbreviation. `source` says how it was found: "iana",
    "local", "label" or "abbreviation". `fixed` is the table entry for a fixed
    abbreviation, which the clock needs for its season check.
    """

    name: str
    tz: tzinfo
    source: str
    description: str | None = None
    fixed: FixedAbbreviation | None = None


def resolve(text: str) -> ResolvedZone:
    """Resolve user input to a time zone.

    Raises AmbiguousZoneError for an ambiguous abbreviation and UnknownZoneError
    for anything unrecognized.
    """
    cleaned = " ".join(text.split())
    folded = cleaned.casefold()

    entry = _label_index().get(folded)
    if isinstance(entry, RegionalLabel):
        return ResolvedZone(
            name=entry.zone,
            tz=zoneinfo.ZoneInfo(entry.zone),
            source="label",
            description=entry.description,
        )
    if isinstance(entry, FixedAbbreviation):
        return ResolvedZone(
            name=entry.abbreviation,
            tz=timezone(entry.offset, entry.abbreviation),
            source="abbreviation",
            description=entry.description,
            fixed=entry,
        )
    if isinstance(entry, AmbiguousAbbreviation):
        raise AmbiguousZoneError(entry.abbreviation, list(entry.meanings))

    key = _iana_index().get(folded)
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

TableEntry = RegionalLabel | FixedAbbreviation | AmbiguousAbbreviation


@functools.cache
def _label_index() -> dict[str, TableEntry]:
    """Casefolded input -> table entry. Refuses duplicate inputs across the table."""
    index: dict[str, TableEntry] = {}

    def add(text: str, entry: TableEntry) -> None:
        folded = text.casefold()
        if folded in index:
            raise ValueError(f"{text!r} appears twice in the label table")
        index[folded] = entry

    for label in REGIONAL_LABELS:
        for text in label.inputs:
            add(text, label)
    for abbreviation in (*FIXED_ABBREVIATIONS, *AMBIGUOUS_ABBREVIATIONS):
        add(abbreviation.abbreviation, abbreviation)
    return index


def _is_supported_iana_key(key: str) -> bool:
    # Region-style identifiers ("Area/Location") plus UTC. The database's legacy
    # single-word names (EST, CET, Japan, GB, ...) are left out: several collide
    # with abbreviations, which the curated table handles explicitly.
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


@functools.cache
def _suggestion_candidates() -> dict[str, str]:
    """Casefolded -> display form, for everything a user could type."""
    candidates = dict(_iana_index())
    for label in REGIONAL_LABELS:
        candidates.update({text.casefold(): text for text in label.inputs})
    for abbreviation in FIXED_ABBREVIATIONS:
        candidates[abbreviation.abbreviation.casefold()] = abbreviation.abbreviation
    return candidates


def _suggest(text: str, limit: int = 3) -> list[str]:
    """Close matches to offer in an error message. Never used to resolve input."""
    iana = _iana_index()
    folded = text.casefold().replace(" ", "_")

    # "Tokyo" or "new york": the last part of an identifier matches exactly.
    by_city = sorted(
        key for fold, key in iana.items() if fold.rsplit("/", 1)[-1] == folded
    )
    if by_city:
        return by_city[:limit]

    candidates = _suggestion_candidates()
    close = difflib.get_close_matches(
        text.casefold(), candidates.keys(), n=limit, cutoff=0.75
    )
    return [candidates[fold] for fold in close]
