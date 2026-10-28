"""The `timebridge` command. Parses arguments and prints; all logic lives in the core modules."""

from __future__ import annotations

from typing import Annotated, NoReturn

import typer

from timebridge import __version__
from timebridge.clock import ZoneTime, format_clock, format_date, format_offset, time_in
from timebridge.errors import LocalZoneError, TimeBridgeError
from timebridge.resolver import local_zone, resolve

# Exit codes: 0 success, 1 something on this computer went wrong,
# 2 the input couldn't be understood (matches the CLI library's usage errors).
EXIT_ENVIRONMENT = 1
EXIT_BAD_INPUT = 2

app = typer.Typer(
    help="Time zones from the command line.",
    context_settings={"help_option_names": ["-h", "--help"]},
    no_args_is_help=True,
    pretty_exceptions_show_locals=False,
)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"timebridge {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool | None,
        typer.Option(
            "--version",
            callback=_version_callback,
            is_eager=True,
            help="Show the version and exit.",
        ),
    ] = None,
) -> None:
    """Time zones from the command line."""


@app.command()
def now(
    zone: Annotated[
        str | None,
        typer.Argument(
            help="An IANA time zone, e.g. America/Chicago. Default: this computer's zone.",
            show_default=False,
        ),
    ] = None,
) -> None:
    """Show the current time, date, abbreviation and UTC offset in a time zone."""
    try:
        resolved = local_zone() if zone is None else resolve(zone)
    except LocalZoneError as exc:
        _fail(exc, EXIT_ENVIRONMENT)
    except TimeBridgeError as exc:
        _fail(exc, EXIT_BAD_INPUT)
    _print_zone_time(time_in(resolved))


def _print_zone_time(info: ZoneTime) -> None:
    header = info.zone.name
    if info.zone.source == "local":
        header += " (this computer)"
    zone_line = format_offset(info.utc_offset)
    if info.abbreviation:
        zone_line = f"{info.abbreviation}, {zone_line}"
    typer.echo(header)
    typer.echo(f"  Time  {format_clock(info.moment)}")
    typer.echo(f"  Date  {format_date(info.moment)}")
    typer.echo(f"  Zone  {zone_line}")


def _fail(exc: Exception, code: int) -> NoReturn:
    typer.echo(f"Error: {exc}", err=True)
    raise typer.Exit(code)
