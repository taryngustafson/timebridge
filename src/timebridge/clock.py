"""Current time in a zone, as plain data. No printing here; the CLI formats it."""

from __future__ import annotations

import zoneinfo
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from timebridge.resolver import ResolvedZone


@dataclass(frozen=True)
class SeasonNote:
    """A fixed abbreviation was asked for while its region uses a different one.

    E.g. EST in July: New York is on EDT, UTC-04:00. The answer still uses the
    abbreviation exactly as typed; this is what the warning tells the user. It names
    the representative place, not the whole region, since some places keep EST all
    year.
    """

    region_name: str
    abbreviation_in_effect: str | None
    offset_in_effect: timedelta
    alternative: str


@dataclass(frozen=True)
class ZoneTime:
    """A moment as seen in one time zone."""

    zone: ResolvedZone
    moment: datetime  # timezone-aware, in `zone`
    abbreviation: str | None  # None when the zone database has no letter abbreviation
    utc_offset: timedelta
    season: SeasonNote | None = None


def time_in(zone: ResolvedZone, at: datetime | None = None) -> ZoneTime:
    """The time in `zone` at `at` (default: now). `at` must be timezone-aware."""
    if at is None:
        at = datetime.now(UTC)
    elif at.tzinfo is None:
        raise ValueError("`at` must be timezone-aware")
    moment = at.astimezone(zone.tz)
    return ZoneTime(
        zone=zone,
        moment=moment,
        abbreviation=_letter_abbreviation(moment.tzname()),
        utc_offset=moment.utcoffset() or timedelta(0),
        season=_season_note(zone, at),
    )


def _season_note(zone: ResolvedZone, at: datetime) -> SeasonNote | None:
    fixed = zone.fixed
    if fixed is None or fixed.region is None or fixed.alternative is None:
        return None
    there = at.astimezone(zoneinfo.ZoneInfo(fixed.region))
    if there.tzname() == fixed.abbreviation:
        return None
    return SeasonNote(
        region_name=fixed.region_name or fixed.region,
        abbreviation_in_effect=_letter_abbreviation(there.tzname()),
        offset_in_effect=there.utcoffset() or timedelta(0),
        alternative=fixed.alternative,
    )


def _letter_abbreviation(name: str | None) -> str | None:
    # Where no abbreviation is in common use, the zone database writes the offset
    # instead ("+04" for Dubai). Report that as "no abbreviation" rather than
    # passing digits off as one.
    if not name or name[0] in "+-":
        return None
    return name


def format_offset(offset: timedelta) -> str:
    """timedelta(hours=-5) -> "UTC-05:00"; timedelta(hours=5, minutes=45) -> "UTC+05:45"."""
    total_minutes = int(offset.total_seconds() // 60)
    sign = "-" if total_minutes < 0 else "+"
    hours, minutes = divmod(abs(total_minutes), 60)
    return f"UTC{sign}{hours:02d}:{minutes:02d}"


def format_clock(moment: datetime) -> str:
    """Both clocks: "11:42 PM (23:42)". Built by hand because "%-I" isn't portable to Windows."""
    hour12 = moment.hour % 12 or 12
    suffix = "AM" if moment.hour < 12 else "PM"
    return f"{hour12}:{moment.minute:02d} {suffix} ({moment.hour:02d}:{moment.minute:02d})"


def format_date(moment: datetime) -> str:
    """"Tuesday, October 27, 2026"."""
    return f"{moment:%A}, {moment:%B} {moment.day}, {moment.year}"
