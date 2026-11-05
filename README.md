# TimeBridge

A small command-line tool for everyday time-zone questions: what time is it there, is
it PST or PDT right now, and when do the clocks change next.

```
$ timebridge now PT
America/Los_Angeles (Pacific Time)
  Time  7:42 AM (07:42)
  Date  Thursday, November 5, 2026
  Zone  PST, UTC-08:00

$ timebridge zone CT
America/Chicago (Central Time)
  Label     CT
  Now       CST, UTC-06:00
  Daylight  not in effect
  Next      CDT, UTC-05:00, from Sunday, March 14, 2027
            2:00 AM (02:00) becomes 3:00 AM (03:00)
```

Works on macOS, Windows and Linux.

## Install

You need **Python 3.12 or newer** and one of two installers: **pipx** or **uv**. Both
install TimeBridge into its own private environment and put the `timebridge` command on
your `PATH`. There's nothing to clone or download first, and nothing to keep afterwards.

**With pipx** ([installing pipx](https://pipx.pypa.io/stable/installation/)):

```
pipx install git+https://github.com/taryngustafson/timebridge.git@v0.1.0
```

**Or with uv** ([installing uv](https://docs.astral.sh/uv/getting-started/installation/)):

```
uv tool install git+https://github.com/taryngustafson/timebridge.git@v0.1.0
```

uv downloads a suitable Python by itself if you don't have 3.12 or newer. With pipx, if
your default Python is older, add `--python python3.12` (or any newer version you have).

Then check it works:

```
timebridge --version
```

If your shell says `command not found`, the installer's command folder isn't on your
`PATH` yet. Run `pipx ensurepath` or `uv tool update-shell`, then open a new terminal.

### Tab completion (optional)

```
timebridge --install-completion
```

Then open a new terminal. Typing `timebridge ` and pressing Tab lists the commands.
This works in zsh, bash, fish and PowerShell. It adds a completion script and one or two
lines to your shell's startup file (`~/.zshrc`, `~/.bashrc`, or your PowerShell
profile). To see the script without installing it, run `timebridge --show-completion`.

### Uninstall

```
pipx uninstall timebridge
```

or `uv tool uninstall timebridge`. If you installed tab completion, also remove the
lines it added to your shell's startup file.

## Usage

```
timebridge now [ZONE]     # the current time, date, abbreviation and UTC offset
timebridge zone [ZONE]    # the zone itself: label, offset, daylight saving, next change
timebridge --help         # or -h, also after a command: timebridge zone -h
```

Leave out `ZONE` to use this computer's time zone.

### What you can type as a zone

Upper or lower case both work.

| Kind | Examples | Notes |
|---|---|---|
| IANA identifier | `America/Chicago`, `Europe/London`, `Asia/Tokyo` | Any zone in the tz database. Not city names on their own yet: `Tokyo` gives "Did you mean Asia/Tokyo?" |
| Regional label | `ET`, `CT`, `MT`, `PT`, `Eastern`, `Pacific Time`, `Alaska`, `Hawaii` | Follows daylight saving: `PT` is PST in winter and PDT in summer |
| Abbreviation | `EST`, `EDT`, `CDT`, `MST`, `MDT`, `PST`, `PDT`, `AKST`, `AKDT`, `HST`, `UTC`, `GMT`, `BST`, `CET`, `CEST`, `JST`, `AEST`, `AEDT` | One fixed offset, all year |

**If you're not sure whether it's EST or EDT, use the regional label (`ET`).**
An abbreviation always means exactly what you typed. If you type one that isn't in use
right now, TimeBridge answers as typed and warns you:

```
$ timebridge now EST      # in July
...
Warning: New York is on EDT (UTC-04:00) right now, not EST. Showing EST (UTC-05:00) as you typed it. For the time in effect there, use ET.
```

Some abbreviations mean more than one thing:

- `CST` (US Central, China, Taipei or Cuba) and `IST` (India, Israel or Ireland) are
  ambiguous. TimeBridge lists the meanings and what to type instead, without guessing.
- `PST` and `CDT` mean the US zones, with a note naming the other meaning
  (Philippine Standard Time, Cuba Daylight Time).

Warnings and notes go to stderr, so the answer itself can be piped or copied cleanly.

## Status and plans

Version 0.1.0 is the first release. Planned for later versions:

- convert a time between zones (`3pm CT` in your own time)
- city names (`Tokyo`, `Denver`)
- the overlap between two people's working hours
- settings, and a private local file of contacts and saved places

See [DESIGN.md](DESIGN.md) for the full design and roadmap.

## Development

```
git clone https://github.com/taryngustafson/timebridge.git
cd timebridge
uv sync
uv run pytest
```

## License

MIT. See [LICENSE](LICENSE).
