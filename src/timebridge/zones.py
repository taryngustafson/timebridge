"""Facts about a time zone itself, as plain data. No printing here; the CLI formats it."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone, tzinfo

from timebridge.clock import ZoneTime, letter_abbreviation, time_in
from timebridge.labels import REGIONAL_LABELS, RegionalLabel
from timebridge.resolver import ResolvedZone

# How far ahead to look for clock changes. Every zone with daylight saving changes
# at least once a year, so a zone with no change in this window doesn't observe it.
LOOKAHEAD_DAYS = 366


@dataclass(frozen=True)
class ClockChange:
    """The next time a zone's clocks change.

    `before` and `after` are the same instant on the wall clock just before and at
    the change: 2:00 AM CST becomes 3:00 AM CDT.
    """

    at: datetime  # the instant, in UTC
    before: datetime
    after: datetime
    abbreviation: str | None  # the abbreviation from the change on, if it has letters
    utc_offset: timedelta  # the offset from the change on


@dataclass(frozen=True)
class ZoneDetails:
    """What `zone` reports. `current` is the zone's clock right now.

    Daylight saving is judged by offsets, not by the database's daylight saving flag:
    it's in effect when the clock is ahead of its lowest offset in the coming year.
    The flag would call Irish winter the shifted season, because Ireland's law
    defines summer time (IST) as its standard time.
    """

    current: ZoneTime
    label: RegionalLabel | None  # the curated label for this zone, if there is one
    observes_dst: bool  # the clocks change at least once in the coming year
    dst_in_effect: bool
    next_change: ClockChange | None


def describe(zone: ResolvedZone, at: datetime | None = None) -> ZoneDetails:
    """Details of `zone` at `at` (default: now). `at` must be timezone-aware."""
    current = time_in(zone, at)
    start = current.moment.astimezone(UTC)
    offsets, next_change = _look_ahead(zone.tz, start)
    observes_dst = len(offsets) > 1
    return ZoneDetails(
        current=current,
        label=_label_for(zone),
        observes_dst=observes_dst,
        dst_in_effect=observes_dst and current.utc_offset > min(offsets),
        next_change=next_change,
    )


def _label_for(zone: ResolvedZone) -> RegionalLabel | None:
    if zone.source not in ("label", "iana", "local"):
        return None  # a fixed abbreviation isn't a zone with a regional label
    return next((label for label in REGIONAL_LABELS if label.zone == zone.name), None)


def _look_ahead(tz: tzinfo, start: datetime) -> tuple[set[timedelta], ClockChange | None]:
    """Offsets used over the coming year, and the first change, found day by day."""
    offsets = {_offset(tz, start)}
    next_change = None
    previous = start
    for day in range(1, LOOKAHEAD_DAYS + 1):
        moment = start + timedelta(days=day)
        offset = _offset(tz, moment)
        if next_change is None and offset != _offset(tz, previous):
            next_change = _pinpoint(tz, previous, moment)
        offsets.add(offset)
        previous = moment
    return offsets, next_change


def _pinpoint(tz: tzinfo, before: datetime, after: datetime) -> ClockChange:
    """Narrow a change known to fall between two moments down to the second."""
    old_offset = _offset(tz, before)
    low = int(before.timestamp())  # still the old offset
    high = int(after.timestamp()) + 1  # already the new offset
    while high - low > 1:
        middle = (low + high) // 2
        if _offset(tz, datetime.fromtimestamp(middle, UTC)) == old_offset:
            low = middle
        else:
            high = middle
    instant = datetime.fromtimestamp(high, UTC)
    after_change = instant.astimezone(tz)
    return ClockChange(
        at=instant,
        before=instant.astimezone(timezone(old_offset)),
        after=after_change,
        abbreviation=letter_abbreviation(after_change.tzname()),
        utc_offset=after_change.utcoffset() or timedelta(0),
    )


def _offset(tz: tzinfo, moment: datetime) -> timedelta:
    return moment.astimezone(tz).utcoffset() or timedelta(0)
