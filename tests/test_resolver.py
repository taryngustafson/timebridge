import pytest

from timebridge import resolver
from timebridge.errors import LocalZoneError, UnknownZoneError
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
        ("UTC", "UTC"),
    ],
)
def test_resolves_iana_identifiers_to_canonical_spelling(text, expected):
    zone = resolve(text)
    assert zone.name == expected
    assert zone.source == "iana"


@pytest.mark.parametrize("text", ["EST", "CET", "Japan", "GB", "PST8PDT", "Factory"])
def test_legacy_single_word_names_are_not_iana_input(text):
    # These collide with abbreviations, which get their own explicit handling.
    with pytest.raises(UnknownZoneError):
        resolve(text)


def test_city_part_alone_is_suggested_never_resolved():
    with pytest.raises(UnknownZoneError) as err:
        resolve("Tokyo")
    assert err.value.suggestions == ["Asia/Tokyo"]
    assert "Did you mean Asia/Tokyo?" in str(err.value)


def test_city_with_space_is_suggested():
    with pytest.raises(UnknownZoneError) as err:
        resolve("new york")
    assert err.value.suggestions == ["America/New_York"]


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
