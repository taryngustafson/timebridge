"""Check the curated table against the tz database itself.

What these tests catch, if a future database release changes something:

- an abbreviation's offset changes, or it appears at an offset the table doesn't list
- a reference zone (`region`) or a suggested input stops using its abbreviation
- one of the representative places below changes (Phoenix, Brisbane, Adak, ...)

What they don't catch: a new place adopting an abbreviation at an offset the table
already lists. The census compares sets of offsets, so a second, unrelated `PST` at
-08:00 would pass. Only the representative places are checked by name.
"""

import functools
import zoneinfo
from collections import defaultdict
from datetime import UTC, datetime, timedelta

import pytest

from timebridge.errors import AmbiguousZoneError
from timebridge.labels import (
    AMBIGUOUS_ABBREVIATIONS,
    FIXED_ABBREVIATIONS,
    REGIONAL_LABELS,
)
from timebridge.resolver import _iana_index, _label_index, resolve

# The 1st and 15th of every month of 2026: both seasons in both hemispheres.
SAMPLES = [datetime(2026, month, day, 12, tzinfo=UTC) for month in range(1, 13) for day in (1, 15)]


@functools.cache
def census():
    """abbreviation -> {offset: zones using it}, and zone -> {(abbreviation, offset)}."""
    by_abbreviation = defaultdict(lambda: defaultdict(set))
    by_zone = defaultdict(set)
    for key in _iana_index().values():
        tz = zoneinfo.ZoneInfo(key)
        for at in SAMPLES:
            local = at.astimezone(tz)
            by_abbreviation[local.tzname()][local.utcoffset()].add(key)
            by_zone[key].add((local.tzname(), local.utcoffset()))
    return by_abbreviation, by_zone


def offsets_in_use(abbreviation):
    return set(census()[0][abbreviation])


def zone_uses(zone, abbreviation, offset):
    return (abbreviation, offset) in census()[1][zone]


@pytest.mark.parametrize("entry", FIXED_ABBREVIATIONS, ids=lambda e: e.abbreviation)
def test_fixed_abbreviation_matches_database(entry):
    expected = {entry.offset} | {meaning.offset for meaning in entry.also_means}
    assert offsets_in_use(entry.abbreviation) == expected


@pytest.mark.parametrize(
    "entry", [e for e in FIXED_ABBREVIATIONS if e.region], ids=lambda e: e.abbreviation
)
def test_region_really_uses_the_abbreviation(entry):
    assert zone_uses(entry.region, entry.abbreviation, entry.offset)


@pytest.mark.parametrize("entry", AMBIGUOUS_ABBREVIATIONS, ids=lambda e: e.abbreviation)
def test_ambiguous_abbreviation_matches_database(entry):
    expected = {meaning.offset for meaning in entry.meanings}
    assert len(expected) > 1
    assert offsets_in_use(entry.abbreviation) == expected


def all_meanings():
    for entry in AMBIGUOUS_ABBREVIATIONS:
        for meaning in entry.meanings:
            yield entry.abbreviation, meaning
    for entry in FIXED_ABBREVIATIONS:
        for meaning in entry.also_means:
            yield entry.abbreviation, meaning


@pytest.mark.parametrize("abbreviation, meaning", list(all_meanings()))
def test_suggested_inputs_resolve_to_that_meaning(abbreviation, meaning):
    for text in meaning.use:
        zone = resolve(text)
        iana = zone.name
        assert zone_uses(iana, abbreviation, meaning.offset), (text, iana)


@pytest.mark.parametrize(
    "entry", [e for e in FIXED_ABBREVIATIONS if e.alternative], ids=lambda e: e.abbreviation
)
def test_alternative_resolves_to_the_region(entry):
    assert resolve(entry.alternative).name == entry.region


@pytest.mark.parametrize("label", REGIONAL_LABELS, ids=lambda l: l.description)
def test_regional_label_zone_exists(label):
    assert label.zone in _iana_index().values()


def test_table_has_no_duplicate_inputs():
    # Building the index raises on duplicates.
    expected = sum(len(label.inputs) for label in REGIONAL_LABELS)
    expected += len(FIXED_ABBREVIATIONS) + len(AMBIGUOUS_ABBREVIATIONS)
    assert len(_label_index()) == expected


@pytest.mark.parametrize("entry", AMBIGUOUS_ABBREVIATIONS, ids=lambda e: e.abbreviation)
def test_ambiguous_abbreviations_never_resolve(entry):
    with pytest.raises(AmbiguousZoneError):
        resolve(entry.abbreviation)


# Places whose clocks the table and the warnings rely on, checked by name. Each row:
# zone, a date, the abbreviation and offset (hours) the zone should show then.
REPRESENTATIVE_PLACES = [
    # Phoenix keeps MST all year while Denver switches: why warnings say "Denver",
    # not "Mountain Time".
    ("America/Phoenix", datetime(2026, 7, 1, 12, tzinfo=UTC), "MST", -7),
    ("America/Denver", datetime(2026, 7, 1, 12, tzinfo=UTC), "MDT", -6),
    # Brisbane keeps AEST all year while Sydney switches.
    ("Australia/Brisbane", datetime(2026, 1, 15, 12, tzinfo=UTC), "AEST", 10),
    ("Australia/Sydney", datetime(2026, 1, 15, 12, tzinfo=UTC), "AEDT", 11),
    # Honolulu has no DST (the `Hawaii` label is "Hawaii Time"); Adak, in the
    # Aleutians, uses HST in winter and HDT in summer (why HST is "Hawaii-Aleutian").
    ("Pacific/Honolulu", datetime(2026, 7, 1, 12, tzinfo=UTC), "HST", -10),
    ("America/Adak", datetime(2026, 1, 15, 12, tzinfo=UTC), "HST", -10),
    ("America/Adak", datetime(2026, 7, 1, 12, tzinfo=UTC), "HDT", -9),
    # GMT and UTC have no reference zone in the table, so check one place each.
    ("Africa/Abidjan", datetime(2026, 7, 1, 12, tzinfo=UTC), "GMT", 0),
    ("UTC", datetime(2026, 7, 1, 12, tzinfo=UTC), "UTC", 0),
]


@pytest.mark.parametrize("zone, at, abbreviation, hours", REPRESENTATIVE_PLACES)
def test_representative_place(zone, at, abbreviation, hours):
    local = at.astimezone(zoneinfo.ZoneInfo(zone))
    assert (local.tzname(), local.utcoffset()) == (abbreviation, timedelta(hours=hours))


def test_honolulu_never_changes_offset():
    assert len(census()[1]["Pacific/Honolulu"]) == 1


@pytest.mark.parametrize(
    "entry", [e for e in FIXED_ABBREVIATIONS if e.region_name], ids=lambda e: e.abbreviation
)
def test_warnings_name_the_reference_place_not_a_region(entry):
    # "Denver is on MDT", never "Mountain Time is on MDT": Phoenix keeps MST.
    place = entry.region.rsplit("/", 1)[-1].replace("_", " ")
    assert entry.region_name == place
