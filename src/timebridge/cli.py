"""The `timebridge` command. Parses arguments and prints; all logic lives in the core modules."""

from __future__ import annotations

from datetime import timedelta
from typing import Annotated, NoReturn

import typer

from timebridge import __version__
from timebridge.clock import ZoneTime, format_clock, format_date, format_offset, time_in
from timebridge.errors import AmbiguousZoneError, LocalZoneError, TimeBridgeError
from timebridge.resolver import ResolvedZone, local_zone, resolve
from timebridge.zones import ZoneDetails, describe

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


ZoneArgument = Annotated[
    str | None,
    typer.Argument(
        help=(
            "A time zone: an IANA identifier (America/Chicago), a regional label "
            "(PT, Eastern) or an abbreviation (EST, JST). Default: this computer's zone."
        ),
        show_default=False,
    ),
]


@app.command()
def now(zone: ZoneArgument = None) -> None:
    """Show the current time, date, abbreviation and UTC offset in a time zone."""
    _print_zone_time(time_in(_resolve_or_exit(zone)))


@app.command()
def zone(zone: ZoneArgument = None) -> None:
    """Show a time zone's name, label, offset and daylight saving, and its next clock change."""
    _print_zone_details(describe(_resolve_or_exit(zone)))


def _resolve_or_exit(zone: str | None) -> ResolvedZone:
    try:
        return local_zone() if zone is None else resolve(zone)
    except LocalZoneError as exc:
        _fail(exc, EXIT_ENVIRONMENT)
    except AmbiguousZoneError as exc:
        _fail_ambiguous(exc)
    except TimeBridgeError as exc:
        _fail(exc, EXIT_BAD_INPUT)


def _print_zone_time(info: ZoneTime) -> None:
    header = info.zone.name
    if info.zone.description:
        header += f" ({info.zone.description})"
    elif info.zone.source == "local":
        header += " (this computer)"
    zone_line = _abbreviation_and_offset(info.abbreviation, info.utc_offset)
    typer.echo(header)
    typer.echo(f"  Time  {format_clock(info.moment)}")
    typer.echo(f"  Date  {format_date(info.moment)}")
    typer.echo(f"  Zone  {zone_line}")
    _print_notes(info)


def _print_zone_details(details: ZoneDetails) -> None:
    info = details.current
    resolved = info.zone
    names = [resolved.description or (details.label and details.label.description)]
    if resolved.source == "local":
        names.append("this computer")
    names = [name for name in names if name]
    header = resolved.name + (f" ({', '.join(names)})" if names else "")

    typer.echo(header)
    if details.label:
        typer.echo(f"  Label     {details.label.inputs[0]}")
    typer.echo(f"  Now       {_abbreviation_and_offset(info.abbreviation, info.utc_offset)}")
    if details.dst_in_effect:
        typer.echo("  Daylight  in effect")
    elif details.observes_dst:
        typer.echo("  Daylight  not in effect")
    else:
        typer.echo("  Daylight  not observed")

    change = details.next_change
    if change:
        typer.echo(
            f"  Next      {_abbreviation_and_offset(change.abbreviation, change.utc_offset)}, "
            f"from {format_date(change.before)}"
        )
        typer.echo(
            f"            {format_clock(change.before)} becomes {format_clock(change.after)}"
        )
    elif resolved.fixed:
        fixed = resolved.fixed
        line = f"none: {fixed.abbreviation} is a fixed offset."
        if fixed.alternative:
            line += f" For the clock in {fixed.region_name}, use {fixed.alternative}."
        typer.echo(f"  Next      {line}")
    else:
        typer.echo("  Next      none in the next year")
    _print_notes(info)


def _abbreviation_and_offset(abbreviation: str | None, offset: timedelta) -> str:
    """"CST, UTC-06:00", or just the offset where the zone has no letter abbreviation."""
    if abbreviation:
        return f"{abbreviation}, {format_offset(offset)}"
    return format_offset(offset)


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
