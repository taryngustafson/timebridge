"""The curated table of regional labels and abbreviations.

This is data, not logic: to support a new label or abbreviation, add an entry here.
Tests check every entry against the tz database, so a wrong offset, a misspelled
zone, or an abbreviation appearing at an unlisted offset fails loudly. They compare
offsets, not places: a new place using an abbreviation at an offset already listed
passes unnoticed (see tests/test_labels.py).

Three kinds of entry:

- RegionalLabel: a region's clock, whatever applies on the date (`PT` is PST in
  winter and PDT in summer). Resolves to an IANA zone.
- FixedAbbreviation: one specific offset (`EST` is always UTC-05:00). `region` is
  a representative zone that uses it seasonally, for the "not in use right now"
  warning. `also_means` lists other meanings the tz database uses, which the CLI
  mentions in a note.
- AmbiguousAbbreviation: meanings that are too evenly used to pick one. Resolving
  it is an error that lists the choices.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta


def _h(hours: float) -> timedelta:
    return timedelta(hours=hours)


@dataclass(frozen=True)
class Meaning:
    """One meaning of an abbreviation, and inputs that select it unambiguously."""

    description: str
    offset: timedelta
    use: tuple[str, ...]


@dataclass(frozen=True)
class RegionalLabel:
    zone: str
    description: str
    inputs: tuple[str, ...]


@dataclass(frozen=True)
class FixedAbbreviation:
    abbreviation: str
    description: str
    offset: timedelta
    region: str | None = None  # IANA zone that uses this abbreviation part of the year
    # How warnings name `region`: its representative place ("Denver"), never the
    # whole region, because some places keep the abbreviation all year (Phoenix
    # stays on MST while Denver is on MDT).
    region_name: str | None = None
    alternative: str | None = None  # input that follows whatever is in effect there
    also_means: tuple[Meaning, ...] = ()


@dataclass(frozen=True)
class AmbiguousAbbreviation:
    abbreviation: str
    meanings: tuple[Meaning, ...]


REGIONAL_LABELS: tuple[RegionalLabel, ...] = (
    RegionalLabel("America/New_York", "Eastern Time", ("ET", "Eastern", "Eastern Time")),
    RegionalLabel("America/Chicago", "Central Time", ("CT", "Central", "Central Time")),
    RegionalLabel("America/Denver", "Mountain Time", ("MT", "Mountain", "Mountain Time")),
    RegionalLabel("America/Los_Angeles", "Pacific Time", ("PT", "Pacific", "Pacific Time")),
    RegionalLabel("America/Anchorage", "Alaska Time", ("Alaska", "Alaska Time")),
    RegionalLabel("Pacific/Honolulu", "Hawaii Time", ("Hawaii", "Hawaii Time")),
)

_EASTERN = dict(region="America/New_York", region_name="New York", alternative="ET")
_CENTRAL = dict(region="America/Chicago", region_name="Chicago", alternative="CT")
_MOUNTAIN = dict(region="America/Denver", region_name="Denver", alternative="MT")
_PACIFIC = dict(region="America/Los_Angeles", region_name="Los Angeles", alternative="PT")
_ALASKA = dict(region="America/Anchorage", region_name="Anchorage", alternative="Alaska")
_UK = dict(region="Europe/London", region_name="London", alternative="Europe/London")
_CENTRAL_EUROPE = dict(
    region="Europe/Berlin", region_name="Berlin", alternative="Europe/Berlin"
)
_EASTERN_AUSTRALIA = dict(
    region="Australia/Sydney", region_name="Sydney", alternative="Australia/Sydney"
)

FIXED_ABBREVIATIONS: tuple[FixedAbbreviation, ...] = (
    FixedAbbreviation("UTC", "Coordinated Universal Time", _h(0)),
    FixedAbbreviation("GMT", "Greenwich Mean Time", _h(0)),
    FixedAbbreviation("EST", "Eastern Standard Time", _h(-5), **_EASTERN),
    FixedAbbreviation("EDT", "Eastern Daylight Time", _h(-4), **_EASTERN),
    FixedAbbreviation(
        "CDT",
        "Central Daylight Time, US",
        _h(-5),
        **_CENTRAL,
        also_means=(Meaning("Cuba Daylight Time", _h(-4), ("America/Havana",)),),
    ),
    FixedAbbreviation("MST", "Mountain Standard Time", _h(-7), **_MOUNTAIN),
    FixedAbbreviation("MDT", "Mountain Daylight Time", _h(-6), **_MOUNTAIN),
    FixedAbbreviation(
        "PST",
        "Pacific Standard Time, US",
        _h(-8),
        **_PACIFIC,
        also_means=(Meaning("Philippine Standard Time", _h(8), ("Asia/Manila",)),),
    ),
    FixedAbbreviation("PDT", "Pacific Daylight Time", _h(-7), **_PACIFIC),
    FixedAbbreviation("AKST", "Alaska Standard Time", _h(-9), **_ALASKA),
    FixedAbbreviation("AKDT", "Alaska Daylight Time", _h(-8), **_ALASKA),
    FixedAbbreviation(
        "HST", "Hawaii-Aleutian Standard Time", _h(-10), region="Pacific/Honolulu"
    ),
    FixedAbbreviation("BST", "British Summer Time", _h(1), **_UK),
    FixedAbbreviation("CET", "Central European Time", _h(1), **_CENTRAL_EUROPE),
    FixedAbbreviation("CEST", "Central European Summer Time", _h(2), **_CENTRAL_EUROPE),
    FixedAbbreviation("JST", "Japan Standard Time", _h(9), region="Asia/Tokyo"),
    FixedAbbreviation(
        "AEST", "Australian Eastern Standard Time", _h(10), **_EASTERN_AUSTRALIA
    ),
    FixedAbbreviation(
        "AEDT", "Australian Eastern Daylight Time", _h(11), **_EASTERN_AUSTRALIA
    ),
)

AMBIGUOUS_ABBREVIATIONS: tuple[AmbiguousAbbreviation, ...] = (
    AmbiguousAbbreviation(
        "CST",
        (
            Meaning("Central Standard Time, US", _h(-6), ("CT", "America/Chicago")),
            Meaning("China Standard Time", _h(8), ("Asia/Shanghai",)),
            Meaning("Taipei Standard Time", _h(8), ("Asia/Taipei",)),
            Meaning("Cuba Standard Time", _h(-5), ("America/Havana",)),
        ),
    ),
    AmbiguousAbbreviation(
        "IST",
        (
            Meaning("India Standard Time", _h(5.5), ("Asia/Kolkata",)),
            Meaning("Israel Standard Time", _h(2), ("Asia/Jerusalem",)),
            Meaning("Irish Standard Time", _h(1), ("Europe/Dublin",)),
        ),
    ),
)
