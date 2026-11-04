from datetime import timedelta

import pytest

from timebridge import resolver
from timebridge.errors import AmbiguousZoneError, LocalZoneError, UnknownZoneError
from timebridge.resolver import local_zone, resolve


@pytest.mark.parametrize(
    "text, expected",
    [
        ("America/Chicago", "America/Chicago"),
        ("america/chicago", "America/Chicago"),  # any case, same answer on every OS
        ("ASIA/TOKYO", "Asia/Tokyo"),
        ("  Europe/London  ", "Europe/London"),
        ("America/Argentina/Buenos_Aires", "America/Argentina/Buenos_Aires"),
        ("Etc/UTC", "Etc/UTC"),
    ],
)
def test_resolves_iana_identifiers_to_canonical_spelling(text, expected):
    zone = resolve(text)
    assert zone.name == expected
    assert zone.source == "iana"


@pytest.mark.parametrize("text", ["Japan", "GB", "PST8PDT", "EST5EDT", "Cuba", "Factory"])
def test_legacy_single_word_names_are_not_iana_input(text):
    with pytest.raises(UnknownZoneError):
        resolve(text)


@pytest.mark.parametrize(
    "text, zone, description",
    [
        ("PT", "America/Los_Angeles", "Pacific Time"),
        ("pt", "America/Los_Angeles", "Pacific Time"),
        ("Pacific", "America/Los_Angeles", "Pacific Time"),
        ("  eastern   TIME ", "America/New_York", "Eastern Time"),
        ("CT", "America/Chicago", "Central Time"),
        ("Mountain Time", "America/Denver", "Mountain Time"),
        ("Alaska", "America/Anchorage", "Alaska Time"),
        ("Hawaii", "Pacific/Honolulu", "Hawaii Time"),
    ],
)
def test_regional_labels_resolve_to_dst_aware_zones(text, zone, description):
    resolved = resolve(text)
    assert resolved.name == zone
    assert resolved.source == "label"
    assert resolved.description == description
    assert resolved.fixed is None


@pytest.mark.parametrize(
    "text, name, hours",
    [("EST", "EST", -5), ("est", "EST", -5), ("PDT", "PDT", -7), ("JST", "JST", 9),
     ("AEDT", "AEDT", 11), ("UTC", "UTC", 0), ("gmt", "GMT", 0)],
)
def test_fixed_abbreviations_resolve_to_their_exact_offset(text, name, hours):
    resolved = resolve(text)
    assert resolved.name == name
    assert resolved.source == "abbreviation"
    assert resolved.tz.utcoffset(None) == timedelta(hours=hours)
    assert resolved.fixed is not None


def test_pst_is_us_with_another_meaning_noted():
    resolved = resolve("PST")
    assert resolved.description == "Pacific Standard Time, US"
    assert [m.use for m in resolved.fixed.also_means] == [("Asia/Manila",)]


@pytest.mark.parametrize("text", ["CST", "cst", "IST"])
def test_ambiguous_abbreviations_list_their_meanings(text):
    with pytest.raises(AmbiguousZoneError) as err:
        resolve(text)
    assert err.value.abbreviation == text.upper()
    assert len(err.value.meanings) >= 3


def test_city_part_alone_is_suggested_never_resolved():
    with pytest.raises(UnknownZoneError) as err:
        resolve("Tokyo")
    assert err.value.suggestions == ["Asia/Tokyo"]
    assert "Did you mean Asia/Tokyo?" in str(err.value)


def test_city_with_space_is_suggested():
    with pytest.raises(UnknownZoneError) as err:
        resolve("new york")
    assert err.value.suggestions == ["America/New_York"]


def test_misspelled_label_gets_close_match():
    with pytest.raises(UnknownZoneError) as err:
        resolve("Pacfic")
    assert "Pacific" in err.value.suggestions


def test_misspelling_gets_close_match():
    with pytest.raises(UnknownZoneError) as err:
        resolve("Amerca/Chicgo")
    assert "America/Chicago" in err.value.suggestions


@pytest.mark.parametrize("text", ["", "   ", "xyzzy", "../../etc/passwd", "Not/A/Zone"])
def test_garbage_is_rejected_cleanly(text):
    with pytest.raises(UnknownZoneError):
        resolve(text)


def test_local_zone_uses_the_computers_setting(monkeypatch):
    monkeypatch.setattr(resolver.tzlocal, "get_localzone_name", lambda: "Europe/Paris")
    zone = local_zone()
    assert zone.name == "Europe/Paris"
    assert zone.source == "local"


@pytest.mark.parametrize("reported", [None, "", "Not/A/Zone"])
def test_local_zone_unusable_answer(monkeypatch, reported):
    monkeypatch.setattr(resolver.tzlocal, "get_localzone_name", lambda: reported)
    with pytest.raises(LocalZoneError):
        local_zone()


def test_local_zone_detection_failure(monkeypatch):
    def broken():
        raise OSError("no time zone configured")

    monkeypatch.setattr(resolver.tzlocal, "get_localzone_name", broken)
    with pytest.raises(LocalZoneError):
        local_zone()
