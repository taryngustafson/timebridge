import pytest
from typer.testing import CliRunner

from timebridge import __version__, resolver
from timebridge.cli import app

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
    assert "IANA time zone" in result.stdout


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
