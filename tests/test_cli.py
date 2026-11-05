import pytest
from typer.testing import CliRunner

from datetime import UTC, datetime

from timebridge import __version__, cli, resolver
from timebridge.cli import app
from timebridge.clock import time_in
from timebridge.zones import describe

runner = CliRunner()


def test_version():
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == f"timebridge {__version__}"


def test_no_arguments_shows_help():
    result = runner.invoke(app, [])
    assert "Usage" in result.output
    assert "now" in result.output


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_help_flags(flag):
    result = runner.invoke(app, [flag])
    assert result.exit_code == 0
    assert "Usage" in result.stdout


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_now_help(flag):
    result = runner.invoke(app, ["now", flag])
    assert result.exit_code == 0
    assert "IANA identifier" in result.stdout


def test_now_with_zone():
    result = runner.invoke(app, ["now", "asia/tokyo"])
    assert result.exit_code == 0
    lines = result.stdout.splitlines()
    assert lines[0] == "Asia/Tokyo"
    assert lines[1].startswith("  Time  ")
    assert lines[2].startswith("  Date  ")
    assert lines[3] == "  Zone  JST, UTC+09:00"


def test_now_zone_without_abbreviation_shows_offset_only():
    result = runner.invoke(app, ["now", "Asia/Dubai"])
    assert result.exit_code == 0
    assert result.stdout.splitlines()[3] == "  Zone  UTC+04:00"


def test_now_defaults_to_this_computer(monkeypatch):
    monkeypatch.setattr(resolver.tzlocal, "get_localzone_name", lambda: "America/Denver")
    result = runner.invoke(app, ["now"])
    assert result.exit_code == 0
    assert result.stdout.splitlines()[0] == "America/Denver (this computer)"


def test_now_unknown_zone_is_bad_input():
    result = runner.invoke(app, ["now", "Tokyo"])
    assert result.exit_code == 2
    assert result.stdout == ""
    assert result.stderr.strip() == "Error: Unknown time zone 'Tokyo'. Did you mean Asia/Tokyo?"


def test_now_local_zone_failure_is_environment_error(monkeypatch):
    monkeypatch.setattr(resolver.tzlocal, "get_localzone_name", lambda: None)
    result = runner.invoke(app, ["now"])
    assert result.exit_code == 1
    assert "Couldn't determine this computer's time zone" in result.stderr
    assert "Traceback" not in result.output


def freeze(monkeypatch, at):
    monkeypatch.setattr(cli, "time_in", lambda zone: time_in(zone, at))


def test_now_regional_label(monkeypatch):
    freeze(monkeypatch, datetime(2026, 7, 1, 19, 0, tzinfo=UTC))
    result = runner.invoke(app, ["now", "PT"])
    assert result.exit_code == 0
    assert result.stdout.splitlines() == [
        "America/Los_Angeles (Pacific Time)",
        "  Time  12:00 PM (12:00)",
        "  Date  Wednesday, July 1, 2026",
        "  Zone  PDT, UTC-07:00",
    ]
    assert result.stderr == ""


def test_now_out_of_season_abbreviation_warns_on_stderr(monkeypatch):
    freeze(monkeypatch, datetime(2026, 7, 1, 17, 0, tzinfo=UTC))
    result = runner.invoke(app, ["now", "EST"])
    assert result.exit_code == 0
    assert result.stdout.splitlines()[0] == "EST (Eastern Standard Time)"
    assert result.stdout.splitlines()[3] == "  Zone  EST, UTC-05:00"
    assert result.stderr.strip() == (
        "Warning: New York is on EDT (UTC-04:00) right now, not EST. "
        "Showing EST (UTC-05:00) as you typed it. For the time in effect there, use ET."
    )


@pytest.mark.parametrize(
    "text, at, zone_line, warning",
    [
        # Phoenix is still on MST in July, so the warning must not say "Mountain Time".
        (
            "MST",
            datetime(2026, 7, 1, 17, 0, tzinfo=UTC),
            "  Zone  MST, UTC-07:00",
            "Warning: Denver is on MDT (UTC-06:00) right now, not MST. "
            "Showing MST (UTC-07:00) as you typed it. For the time in effect there, use MT.",
        ),
        # Brisbane is still on AEST in January, so the warning names Sydney.
        (
            "AEST",
            datetime(2026, 1, 15, 2, 0, tzinfo=UTC),
            "  Zone  AEST, UTC+10:00",
            "Warning: Sydney is on AEDT (UTC+11:00) right now, not AEST. "
            "Showing AEST (UTC+10:00) as you typed it. "
            "For the time in effect there, use Australia/Sydney.",
        ),
    ],
)
def test_out_of_season_warning_names_the_place_not_the_region(
    monkeypatch, text, at, zone_line, warning
):
    freeze(monkeypatch, at)
    result = runner.invoke(app, ["now", text])
    assert result.exit_code == 0
    assert result.stdout.splitlines()[3] == zone_line  # answered as typed
    assert result.stderr.strip() == warning


def test_now_pst_notes_the_other_meaning(monkeypatch):
    freeze(monkeypatch, datetime(2026, 1, 15, 20, 0, tzinfo=UTC))
    result = runner.invoke(app, ["now", "PST"])
    assert result.exit_code == 0
    assert result.stdout.splitlines()[0] == "PST (Pacific Standard Time, US)"
    assert result.stderr.strip() == (
        "Note: PST also means Philippine Standard Time (UTC+08:00); "
        "for that, use Asia/Manila."
    )


def test_now_ambiguous_abbreviation_lists_choices():
    result = runner.invoke(app, ["now", "CST"])
    assert result.exit_code == 2
    assert result.stdout == ""
    assert result.stderr.splitlines() == [
        "Error: 'CST' is ambiguous. It can mean:",
        "  Central Standard Time, US  UTC-06:00  use CT or America/Chicago",
        "  China Standard Time        UTC+08:00  use Asia/Shanghai",
        "  Taipei Standard Time       UTC+08:00  use Asia/Taipei",
        "  Cuba Standard Time         UTC-05:00  use America/Havana",
    ]


def freeze_zone(monkeypatch, at):
    monkeypatch.setattr(cli, "describe", lambda zone: describe(zone, at))


def test_help_lists_zone():
    assert "zone" in runner.invoke(app, ["--help"]).stdout


def test_zone_regional_label(monkeypatch):
    freeze_zone(monkeypatch, datetime(2026, 11, 4, 15, 0, tzinfo=UTC))
    result = runner.invoke(app, ["zone", "CT"])
    assert result.exit_code == 0
    assert result.stdout.splitlines() == [
        "America/Chicago (Central Time)",
        "  Label     CT",
        "  Now       CST, UTC-06:00",
        "  Daylight  not in effect",
        "  Next      CDT, UTC-05:00, from Sunday, March 14, 2027",
        "            2:00 AM (02:00) becomes 3:00 AM (03:00)",
    ]
    assert result.stderr == ""


def test_zone_fall_back(monkeypatch):
    freeze_zone(monkeypatch, datetime(2026, 7, 1, 12, 0, tzinfo=UTC))
    result = runner.invoke(app, ["zone", "America/Chicago"])
    assert result.stdout.splitlines()[3:] == [
        "  Daylight  in effect",
        "  Next      CST, UTC-06:00, from Sunday, November 1, 2026",
        "            2:00 AM (02:00) becomes 1:00 AM (01:00)",
    ]


def test_zone_without_daylight_saving_or_abbreviation(monkeypatch):
    freeze_zone(monkeypatch, datetime(2026, 7, 1, 12, 0, tzinfo=UTC))
    result = runner.invoke(app, ["zone", "Asia/Dubai"])
    assert result.exit_code == 0
    assert result.stdout.splitlines() == [
        "Asia/Dubai",
        "  Now       UTC+04:00",
        "  Daylight  not observed",
        "  Next      none in the next year",
    ]


def test_zone_fixed_abbreviation_out_of_season(monkeypatch):
    freeze_zone(monkeypatch, datetime(2026, 7, 1, 12, 0, tzinfo=UTC))
    result = runner.invoke(app, ["zone", "EST"])
    assert result.exit_code == 0
    assert result.stdout.splitlines() == [
        "EST (Eastern Standard Time)",
        "  Now       EST, UTC-05:00",
        "  Daylight  not observed",
        "  Next      none: EST is a fixed offset. For the clock in New York, use ET.",
    ]
    assert result.stderr.startswith("Warning: New York is on EDT (UTC-04:00) right now, not EST.")


def test_zone_fixed_abbreviation_without_region(monkeypatch):
    freeze_zone(monkeypatch, datetime(2026, 7, 1, 12, 0, tzinfo=UTC))
    result = runner.invoke(app, ["zone", "UTC"])
    assert result.stdout.splitlines()[-1] == "  Next      none: UTC is a fixed offset."


def test_zone_defaults_to_this_computer(monkeypatch):
    monkeypatch.setattr(resolver.tzlocal, "get_localzone_name", lambda: "America/Denver")
    result = runner.invoke(app, ["zone"])
    assert result.exit_code == 0
    assert result.stdout.splitlines()[:2] == [
        "America/Denver (Mountain Time, this computer)",
        "  Label     MT",
    ]


@pytest.mark.parametrize(
    "args, code, message",
    [
        (["zone", "CST"], 2, "Error: 'CST' is ambiguous. It can mean:"),
        (["zone", "Tokyo"], 2, "Error: Unknown time zone 'Tokyo'. Did you mean Asia/Tokyo?"),
    ],
)
def test_zone_errors(args, code, message):
    result = runner.invoke(app, args)
    assert result.exit_code == code
    assert result.stdout == ""
    assert result.stderr.splitlines()[0] == message


def test_zone_local_zone_failure_is_environment_error(monkeypatch):
    monkeypatch.setattr(resolver.tzlocal, "get_localzone_name", lambda: None)
    result = runner.invoke(app, ["zone"])
    assert result.exit_code == 1
    assert "Couldn't determine this computer's time zone" in result.stderr
