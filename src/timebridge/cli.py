"""The `timebridge` command. Parses arguments and prints; all logic lives in the core modules."""

from __future__ import annotations

from typing import Annotated, NoReturn

import typer

from timebridge import __version__
from timebridge.clock import ZoneTime, format_clock, format_date, format_offset, time_in
from timebridge.errors import AmbiguousZoneError, LocalZoneError, TimeBridgeError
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
            help=(
                "A time zone: an IANA identifier (America/Chicago), a regional label "
                "(PT, Eastern) or an abbreviation (EST, JST). Default: this computer's zone."
            ),
            show_default=False,
        ),
    ] = None,
) -> None:
    """Show the current time, date, abbreviation and UTC offset in a time zone."""
    try:
        resolved = local_zone() if zone is None else resolve(zone)
    except LocalZoneError as exc:
        _fail(exc, EXIT_ENVIRONMENT)
    except AmbiguousZoneError as exc:
        _fail_ambiguous(exc)
    except TimeBridgeError as exc:
        _fail(exc, EXIT_BAD_INPUT)
    _print_zone_time(time_in(resolved))


def _print_zone_time(info: ZoneTime) -> None:
    header = info.zone.name
    if info.zone.description:
        header += f" ({info.zone.description})"
    elif info.zone.source == "local":
        header += " (this computer)"
    zone_line = format_offset(info.utc_offset)
    if info.abbreviation:
        zone_line = f"{info.abbreviation}, {zone_line}"
    typer.echo(header)
    typer.echo(f"  Time  {format_clock(info.moment)}")
    typer.echo(f"  Date  {format_date(info.moment)}")
    typer.echo(f"  Zone  {zone_line}")
    _print_notes(info)


def _print_notes(info: ZoneTime) -> None:
    """Warnings and notes go to stderr, so the answer on stdout stays clean."""
    if info.season:
        season = info.season
        in_effect = format_offset(season.offset_in_effect)
        if season.abbreviation_in_effect:
            in_effect = f"{season.abbreviation_in_effect} ({in_effect})"
        typer.echo(
            f"Warning: {season.region_name} is on {in_effect} right now, not "
            f"{info.zone.name}. Showing {info.zone.name} "
            f"({format_offset(info.utc_offset)}) as you typed it. "
            f"For the time in effect there, use {season.alternative}.",
            err=True,
        )
    if info.zone.fixed:
        for meaning in info.zone.fixed.also_means:
            typer.echo(
                f"Note: {info.zone.name} also means {meaning.description} "
                f"({format_offset(meaning.offset)}); for that, use {_or(meaning.use)}.",
                err=True,
            )


def _fail_ambiguous(exc: AmbiguousZoneError) -> NoReturn:
    rows = [
        (m.description, format_offset(m.offset), "use " + _or(m.use)) for m in exc.meanings
    ]
    width = max(len(description) for description, _, _ in rows)
    typer.echo(f"Error: {exc} It can mean:", err=True)
    for description, offset, use in rows:
        typer.echo(f"  {description:<{width}}  {offset}  {use}", err=True)
    raise typer.Exit(EXIT_BAD_INPUT)


def _or(items: tuple[str, ...]) -> str:
    return " or ".join(items)


def _fail(exc: Exception, code: int) -> NoReturn:
    typer.echo(f"Error: {exc}", err=True)
    raise typer.Exit(code)
