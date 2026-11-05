from datetime import UTC, datetime, timedelta

import pytest

from timebridge.resolver import resolve
from timebridge.zones import describe


def utc(*args):
    return datetime(*args, tzinfo=UTC)


def hours(h):
    return timedelta(hours=h)


@pytest.mark.parametrize(
    "text, at, in_effect, change_at, before, after, abbreviation, offset",
    [
        # US spring forward 2027: 2:00 AM CST becomes 3:00 AM CDT.
        ("CT", utc(2026, 11, 4, 15), False, utc(2027, 3, 14, 8), "02:00", "03:00", "CDT", -5),
        # US fall back 2026: 2:00 AM CDT becomes 1:00 AM CST.
        ("CT", utc(2026, 7, 1), True, utc(2026, 11, 1, 7), "02:00", "01:00", "CST", -6),
        # Southern hemisphere: Sydney leaves daylight saving in April.
        (
            "Australia/Sydney", utc(2026, 1, 15), True,
            utc(2026, 4, 4, 16), "03:00", "02:00", "AEST", 10,
        ),
        # A 30-minute shift, and no letter abbreviation.
        (
            "Australia/Lord_Howe", utc(2026, 1, 15), True,
            utc(2026, 4, 4, 15), "02:00", "01:30", None, 10.5,
        ),
        # Ireland: summer (IST) counts as daylight saving, whatever the database flag says.
        ("Europe/Dublin", utc(2026, 7, 1), True, utc(2026, 10, 25, 1), "02:00", "01:00", "GMT", 0),
        ("Europe/Dublin", utc(2026, 1, 15), False, utc(2026, 3, 29, 1), "01:00", "02:00", "IST", 1),
    ],
)
def test_zone_with_daylight_saving(
    text, at, in_effect, change_at, before, after, abbreviation, offset
):
    details = describe(resolve(text), at)
    assert details.observes_dst
    assert details.dst_in_effect is in_effect
    change = details.next_change
    assert change.at == change_at
    assert (f"{change.before:%H:%M}", f"{change.after:%H:%M}") == (before, after)
    assert (change.abbreviation, change.utc_offset) == (abbreviation, hours(offset))


def test_change_found_to_the_second():
    one_second_before = utc(2027, 3, 14, 7, 59, 59)
    assert describe(resolve("CT"), one_second_before).next_change.at == utc(2027, 3, 14, 8)
    # At the change itself, the next one is the fall-back change.
    at_change = describe(resolve("CT"), utc(2027, 3, 14, 8))
    assert at_change.dst_in_effect
    assert at_change.next_change.at == utc(2027, 11, 7, 7)


@pytest.mark.parametrize("text", ["Hawaii", "Asia/Dubai", "Asia/Tokyo", "UTC", "EST", "JST"])
def test_no_daylight_saving(text):
    details = describe(resolve(text), utc(2026, 7, 1))
    assert not details.observes_dst
    assert not details.dst_in_effect
    assert details.next_change is None


@pytest.mark.parametrize(
    "text, label",
    [
        ("CT", "CT"),  # a label
        ("america/chicago", "CT"),  # an IANA id with a curated label
        ("Hawaii Time", "Hawaii"),
        ("Asia/Tokyo", None),  # no curated label: none invented
        ("EST", None),  # a fixed abbreviation isn't a regional zone
    ],
)
def test_label(text, label):
    found = describe(resolve(text), utc(2026, 7, 1)).label
    assert (found.inputs[0] if found else None) == label


def test_fixed_abbreviation_keeps_its_season_note():
    details = describe(resolve("EST"), utc(2026, 7, 1, 12))
    assert details.current.abbreviation == "EST"
    assert details.current.season.abbreviation_in_effect == "EDT"
