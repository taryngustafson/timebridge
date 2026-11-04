from datetime import UTC, datetime, timedelta

import pytest

from timebridge.clock import format_clock, format_date, format_offset, time_in
from timebridge.resolver import resolve


def utc(*args):
    return datetime(*args, tzinfo=UTC)


@pytest.mark.parametrize(
    "zone, at, clock, abbreviation, offset",
    [
        # US spring forward: 2026-03-08, 2:00 AM local jumps to 3:00 AM.
        ("America/New_York", utc(2026, 3, 8, 6, 59), "1:59 AM (01:59)", "EST", "UTC-05:00"),
        ("America/New_York", utc(2026, 3, 8, 7, 0), "3:00 AM (03:00)", "EDT", "UTC-04:00"),
        # US fall back: 2026-11-01, 2:00 AM local goes back to 1:00 AM.
        ("America/New_York", utc(2026, 11, 1, 5, 59), "1:59 AM (01:59)", "EDT", "UTC-04:00"),
        ("America/New_York", utc(2026, 11, 1, 6, 0), "1:00 AM (01:00)", "EST", "UTC-05:00"),
        # Europe falls back a week earlier than the US (2026-10-25).
        ("Europe/London", utc(2026, 10, 24, 12, 0), "1:00 PM (13:00)", "BST", "UTC+01:00"),
        ("Europe/London", utc(2026, 10, 26, 12, 0), "12:00 PM (12:00)", "GMT", "UTC+00:00"),
        # Southern hemisphere: daylight time in (northern) winter.
        ("Australia/Sydney", utc(2026, 1, 15, 0, 0), "11:00 AM (11:00)", "AEDT", "UTC+11:00"),
        ("Australia/Sydney", utc(2026, 7, 15, 0, 0), "10:00 AM (10:00)", "AEST", "UTC+10:00"),
        # Offsets that aren't whole hours, and zones without a letter abbreviation.
        ("Asia/Kolkata", utc(2026, 6, 1, 0, 0), "5:30 AM (05:30)", "IST", "UTC+05:30"),
        ("Asia/Kathmandu", utc(2026, 6, 1, 0, 0), "5:45 AM (05:45)", None, "UTC+05:45"),
        ("America/St_Johns", utc(2026, 1, 15, 12, 0), "8:30 AM (08:30)", "NST", "UTC-03:30"),
        ("Asia/Dubai", utc(2026, 6, 1, 0, 0), "4:00 AM (04:00)", None, "UTC+04:00"),
        ("UTC", utc(2026, 6, 1, 0, 0), "12:00 AM (00:00)", "UTC", "UTC+00:00"),
    ],
)
def test_time_in_zone(zone, at, clock, abbreviation, offset):
    info = time_in(resolve(zone), at)
    assert format_clock(info.moment) == clock
    assert info.abbreviation == abbreviation
    assert format_offset(info.utc_offset) == offset


@pytest.mark.parametrize(
    "text, at, in_effect, alternative",
    [
        ("EST", utc(2026, 7, 1, 12), ("EDT", timedelta(hours=-4)), "ET"),
        ("PST", utc(2026, 10, 29, 12), ("PDT", timedelta(hours=-7)), "PT"),
        ("PDT", utc(2026, 11, 2, 12), ("PST", timedelta(hours=-8)), "PT"),
        ("BST", utc(2026, 1, 15, 12), ("GMT", timedelta(0)), "Europe/London"),
        ("CET", utc(2026, 7, 1, 12), ("CEST", timedelta(hours=2)), "Europe/Berlin"),
        ("AEDT", utc(2026, 7, 1, 12), ("AEST", timedelta(hours=10)), "Australia/Sydney"),
    ],
)
def test_out_of_season_abbreviation_is_answered_literally_with_a_note(
    text, at, in_effect, alternative
):
    info = time_in(resolve(text), at)
    assert info.abbreviation == text  # never silently switched
    assert (info.season.abbreviation_in_effect, info.season.offset_in_effect) == in_effect
    assert info.season.alternative == alternative


@pytest.mark.parametrize(
    "text, at",
    [
        ("EST", utc(2026, 1, 15, 12)),
        ("PDT", utc(2026, 10, 29, 12)),
        ("JST", utc(2026, 7, 1, 12)),  # no DST: never out of season
        ("HST", utc(2026, 7, 1, 12)),
        ("GMT", utc(2026, 7, 1, 12)),  # no region attached
        ("UTC", utc(2026, 7, 1, 12)),
    ],
)
def test_in_season_abbreviation_has_no_note(text, at):
    assert time_in(resolve(text), at).season is None


def test_label_and_iana_input_have_no_season_note():
    at = utc(2026, 7, 1, 12)
    assert time_in(resolve("ET"), at).season is None
    assert time_in(resolve("America/New_York"), at).season is None


def test_fixed_abbreviation_keeps_its_offset_all_year():
    info = time_in(resolve("EST"), utc(2026, 7, 1, 12))
    assert format_clock(info.moment) == "7:00 AM (07:00)"
    assert format_offset(info.utc_offset) == "UTC-05:00"


def test_week_when_new_york_is_four_hours_behind_london():
    # 2026-10-26: Europe has left summer time, the US hasn't yet.
    at = utc(2026, 10, 26, 16, 0)
    ny = time_in(resolve("America/New_York"), at).moment
    london = time_in(resolve("Europe/London"), at).moment
    assert london.hour - ny.hour == 4


def test_date_can_differ_from_utc():
    info = time_in(resolve("Asia/Tokyo"), utc(2026, 10, 27, 16, 0))
    assert format_date(info.moment) == "Wednesday, October 28, 2026"


def test_defaults_to_now():
    before = datetime.now(UTC)
    info = time_in(resolve("UTC"))
    assert abs(info.moment - before) < timedelta(seconds=5)


def test_naive_datetime_is_rejected():
    with pytest.raises(ValueError):
        time_in(resolve("UTC"), datetime(2026, 1, 1))


@pytest.mark.parametrize(
    "offset, expected",
    [
        (timedelta(0), "UTC+00:00"),
        (timedelta(hours=-5), "UTC-05:00"),
        (timedelta(hours=-3, minutes=-30), "UTC-03:30"),
        (timedelta(hours=5, minutes=45), "UTC+05:45"),
        (timedelta(hours=14), "UTC+14:00"),
    ],
)
def test_format_offset(offset, expected):
    assert format_offset(offset) == expected


@pytest.mark.parametrize(
    "hour, minute, expected",
    [
        (0, 0, "12:00 AM (00:00)"),  # midnight
        (0, 5, "12:05 AM (00:05)"),
        (11, 59, "11:59 AM (11:59)"),
        (12, 0, "12:00 PM (12:00)"),  # noon
        (13, 0, "1:00 PM (13:00)"),
        (23, 59, "11:59 PM (23:59)"),
    ],
)
def test_format_clock(hour, minute, expected):
    assert format_clock(datetime(2026, 1, 1, hour, minute)) == expected
