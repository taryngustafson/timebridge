# TimeBridge design

Public design notes. **Every name, person and example in this file and every other file
that ships is invented** (Alice, Bob). Cities are well-known public places.

| | |
|---|---|
| Project | TimeBridge |
| GitHub repository | `timebridge` |
| CLI command | `timebridge` |
| Python package | `timebridge` |
| Language | Python 3.12+ |
| CLI library | Typer (help, and optional tab completion for zsh, bash, fish, PowerShell) |
| License | MIT |
| Install | `pipx` from GitHub first; PyPI once 0.1.0 is tested (package layout is already PyPI-ready) |

## Goals

A fast, forgiving command-line tool for everyday time-zone questions when you work with
people in other zones. It should:

1. Accept times the way people type them: `13:00`, `1pm`, `1:00PM`, `1:30 pm`, `9-5:30`,
   `noon`, `midnight`, `12pm`, `12am`.
2. Accept places the way people think of them: IANA names (`America/Chicago`), regional
   labels (`Pacific`, `ET`), specific abbreviations (`PDT`), city names, saved places and
   contacts, all through one shared resolver.
3. Always get daylight saving time right, for the date in question, not just "now".
4. Never guess silently. When an input is ambiguous, explain why and list the choices.
5. Work the same on macOS, Windows and Linux.
6. Support tab completion for commands, options and (where practical) values.
7. Grow by small, finished, published releases (see Roadmap).

## Design principles

- **Explicit subcommands are the canonical interface.** The tool never infers intent
  from the shape of free-form input.
- **Shortcuts come later, if ever, as deterministic aliases** that can never shadow or
  change the meaning of an existing command.
- **Consistency.** The same concept uses the same argument or flag name in every command
  (`--from`, `--to`, `--date`, `--hours`). Conventional flags (`--help`, `--version`).
  Sensible defaults: anything left out means "my zone" and "now".
  `-h` is reserved as the short form of `--help` on every command, so no option may
  use it (e.g. a future `--hours` can't be `-h`).
- **One resolver.** Every command turns user input into a zone through the same code
  path (below), so a new kind of location is added once and works everywhere.
- **Core logic is separate from the CLI.** `resolver`, `clock` and future core modules
  return plain data and raise typed errors; `cli.py` only parses arguments and prints.
  Future features (and other front ends) reuse the core.
- **No invented names.** Friendly names and abbreviations come only from reliable
  sources (the tz database, or a curated table with documented meanings). Where none
  exists, show the UTC offset.
- **Helpful errors.** Every expected failure is one plain line on stderr, no traceback,
  with a suggestion where possible.

## Command namespace

Top-level commands answer questions; grouped commands manage saved data. Only the
commands in the current release exist; the rest reserve the names.

```bash
timebridge now Tokyo                       # current time there        (0.1.0, cities 0.3.0)
timebridge zone Pacific                    # zone info + abbreviation  (0.1.0)
timebridge convert 3pm --from ET --to PT   # convert a time            (0.2.0)
timebridge overlap ET PT                   # shared working hours      (0.4.0)
timebridge config set ...                  # settings                  (0.5.0)
timebridge contact add | list | ...        # people                    (0.6.0)
timebridge place add | list | ...          # saved places              (0.6.0)
```

## The resolver

Input text → a resolved location: an IANA zone plus how it was matched (and, for a
specific abbreviation, which one). Lookup layers, tried in a fixed, documented order,
each added in its own release:

| Layer | Example input | Release |
|---|---|---|
| IANA identifier | `America/Chicago` | 0.1.0 |
| Regional label (DST-aware) | `ET`, `PT`, `Eastern`, `Pacific` | 0.1.0 |
| Specific abbreviation | `EST`, `EDT`, `PDT` | 0.1.0 |
| City (built-in table) | `Tokyo`, `Denver` | 0.3.0 |
| Saved place | `Springfield` | 0.6.0 |
| Contact | `Alice` | 0.6.0 |

**IANA identifiers** match case-insensitively and are always printed in canonical
spelling (macOS accepts `asia/tokyo` only because its file system ignores case; Linux
doesn't, so the tool matches names itself). The database's legacy single-word names
(`EST`, `CET`, `Japan`, `GB`, `PST8PDT`, ...) are **not** accepted as IANA input, because
several collide with abbreviations; the curated table decides what those mean. `UTC` is
the one single-word name accepted.

**Suggestions are never resolutions.** Unknown input gets "Did you mean ...?" (e.g.
`Tokyo` → `Asia/Tokyo`), but the command still fails until the user types a supported
input.

**Ambiguity is an error with help, never a guess.** If an input matches more than one
zone (e.g. `CST` = US Central Standard *or* China Standard; `IST` = India, Israel or
Irish), the tool explains the ambiguity and lists the supported, unambiguous inputs for
each meaning. When a later layer collides with an earlier one (a contact named like a
city), the same rule applies.

**Regional labels vs. specific abbreviations.**

- `ET`, `PT`, `Eastern`, `Pacific` mean "that region's clock, whatever applies on the
  date": EST in winter, EDT in summer.
- `EST`, `PDT` etc. are specific: a fixed offset (EST is always UTC−5). If someone uses
  one outside its season (`EST` in July), the tool answers for exactly what was typed and
  adds a note: "EST is not in use right now; Eastern time is currently EDT (UTC−4). Did you
  mean ET?"

## Features

| # | Feature | Command | Release |
|---|---|---|---|
| F6 | Current abbreviation and zone info | `zone` | 0.1.0 |
| F2 | Current time somewhere | `now` | 0.1.0 (cities 0.3.0) |
| F1 | Convert a time between zones | `convert` | 0.2.0 |
| F4 | Workday overlap | `overlap` | 0.4.0 |
| F5 | Contacts | `contact` | 0.6.0 |
| F7 | Saved places | `place` | 0.6.0 |
| F3 | Reverse lookup: where is it about 13:00 right now? | tbd | later |
| F8 | Output in the reader's clock (24-hour by region) | tbd | later |

### Time input (from 0.2.0)

12-hour and 24-hour formats, plus `noon` (12:00) and `midnight` (00:00 at the **start**
of the given day; printed as "midnight (start of Tue)"). `12am` = midnight, `12pm` = noon.

### `now` vs `zone`

- `now` is about the clock: current time (12- and 24-hour), date, abbreviation, UTC
  offset. `timebridge now` with no argument uses this computer's zone.
- `zone` is about the zone: IANA identifier, friendly regional name where a reliable one
  exists (`Pacific`), regional label (`PT`), current abbreviation, UTC offset, and
  whether daylight saving is in effect. The **next clock change** is included (it
  turned out simple; approved 2026-11-04).
- Many zones have no letter abbreviation (the database writes Dubai as `+04`); show the
  offset instead of inventing letters.
- **Daylight saving is judged by offsets**: in effect when the clock is ahead of its
  lowest offset in the coming year; "not observed" when the offset doesn't change in the
  coming year. The tz database's own daylight-saving flag isn't used, because it calls
  Irish winter the shifted season (Irish law makes summer time, IST, the standard).
  Side effect: Morocco reads "in effect" outside Ramadan, when it is on +01.
- The next clock change is found by stepping a day at a time for a year, then narrowing
  to the second.

Current `zone` output (stage 3):

```
$ timebridge zone CT
America/Chicago (Central Time)
  Label     CT
  Now       CST, UTC-06:00
  Daylight  not in effect
  Next      CDT, UTC-05:00, from Sunday, March 14, 2027
            2:00 AM (02:00) becomes 3:00 AM (03:00)
```

The friendly name and label come only from the curated table (an IANA id like
`America/Chicago` gets them too; `Asia/Tokyo` gets none). A fixed abbreviation (`EST`)
reports "Daylight not observed" and "Next none: EST is a fixed offset", plus the input
for the real clock there (`ET`). With no argument, `zone` uses this computer's zone.

Current `now` output (stage 1):

```
$ timebridge now Asia/Tokyo
Asia/Tokyo
  Time  12:50 AM (00:50)
  Date  Wednesday, October 28, 2026
  Zone  JST, UTC+09:00
```

### Supported labels and abbreviations (0.1.0)

Defined in `src/timebridge/labels.py`; matched case-insensitively. Tests compare every
entry with the tz database, sampled on the 1st and 15th of each month of 2026. They
catch a changed offset, an abbreviation appearing at an offset the table doesn't
list, a reference zone that stops using its abbreviation, and changes at a few
representative places (Phoenix, Brisbane, Adak). They compare offsets, not places, so
they can't tell when a new place adopts an abbreviation at an offset already listed
(a second, unrelated `PST` at -08:00 would pass). That needs a human eye on tz
database release notes.

**Regional labels** follow daylight saving:

| Input | Zone | Name |
|---|---|---|
| `ET`, `Eastern`, `Eastern Time` | America/New_York | Eastern Time |
| `CT`, `Central`, `Central Time` | America/Chicago | Central Time |
| `MT`, `Mountain`, `Mountain Time` | America/Denver | Mountain Time |
| `PT`, `Pacific`, `Pacific Time` | America/Los_Angeles | Pacific Time |
| `Alaska`, `Alaska Time` | America/Anchorage | Alaska Time |
| `Hawaii`, `Hawaii Time` | Pacific/Honolulu | Hawaii Time |

**Fixed abbreviations** are one exact offset all year:

| Abbreviation | Offset | Out-of-season check against |
|---|---|---|
| `UTC`, `GMT` | +00:00 | none |
| `EST` / `EDT` | -05:00 / -04:00 | America/New_York (suggests `ET`) |
| `CDT` | -05:00 | America/Chicago (suggests `CT`) |
| `MST` / `MDT` | -07:00 / -06:00 | America/Denver (suggests `MT`) |
| `PST` / `PDT` | -08:00 / -07:00 | America/Los_Angeles (suggests `PT`) |
| `AKST` / `AKDT` | -09:00 / -08:00 | America/Anchorage (suggests `Alaska`) |
| `HST` | -10:00 | none needed (no DST) |
| `BST` | +01:00 | Europe/London |
| `CET` / `CEST` | +01:00 / +02:00 | Europe/Berlin |
| `JST` | +09:00 | none needed (no DST) |
| `AEST` / `AEDT` | +10:00 / +11:00 | Australia/Sydney |

When a fixed abbreviation isn't the one in use in its reference zone (`EST` in July),
the answer still uses exactly what was typed, and a warning on stderr names the
abbreviation in effect and the input that follows it (`ET`). The warning names the
reference zone's representative place ("New York is on EDT"), not the whole region,
because some places keep the abbreviation all year (Phoenix stays on MST while Denver
is on MDT; Brisbane stays on AEST while Sydney is on AEDT).

**US meaning with a note.** The tz database also uses `PST` for Philippine Standard Time
(+08:00, Asia/Manila) and `CDT` for Cuba Daylight Time (-04:00, America/Havana). These
resolve to the US meaning, and every answer prints a note naming the other meaning.

**Ambiguous: never resolved.** The input fails (exit 2) and lists the meanings:

| Abbreviation | Meanings |
|---|---|
| `CST` | Central Standard Time, US (-06:00); China Standard Time (+08:00); Taipei Standard Time (+08:00); Cuba Standard Time (-05:00) |
| `IST` | India Standard Time (+05:30); Israel Standard Time (+02:00); Irish Standard Time (+01:00) |

`BST` is not ambiguous in the tz database (it uses `+06` for Bangladesh, not BST).

### Output streams

The answer goes to stdout; warnings, notes and errors go to stderr, so the answer can be
piped or copied without them.

### Exit codes

`0` success; `1` a problem on this computer (e.g. its time zone can't be detected);
`2` input that couldn't be understood (same code the CLI library uses for usage errors).

### F4 overlap

- Each side has a zone and a working range; default range for both: your own hours.
- Output the shared window in your time and theirs, plus its length; if none, say so.
- Date-aware: DST changes happen on different dates worldwide. Europe left summer time on
  2026-10-25 and the US on 2026-11-01, so for that week New York was 4 hours behind
  London instead of 5. Default date is today; `--date` overrides.
- Ranges can cross midnight on one side.

### F3 reverse lookup (later)

"Which zones are at approximately this local time right now?" `13:00` returns the UTC
offsets currently near 13:00, each with example cities.

### F8 (later)

12- vs 24-hour preference by the target region (Unicode CLDR data has this), overridable
per contact.

## Cross-platform notes

- `zoneinfo` (standard library) reads the OS zone database on macOS/Linux. Windows has
  none, so the package depends on `tzdata`.
- The computer's own IANA zone: the `tzlocal` package, on all three systems.
- Config, contacts and saved places live in the OS config directory (`platformdirs`):
  `~/.config/timebridge/` on Linux, `~/Library/Application Support/timebridge/` on macOS,
  `%APPDATA%\timebridge\` on Windows. **Never in the repository.**
- Tests run on macOS, Windows and Linux through GitHub Actions.

## Privacy

Contacts and saved places hold real people's names and locations. They live only in the
user's config directory. Tests, docs and examples use fictional people.

## Release discipline

- One goal per release, with written acceptance criteria before work starts.
- Each release is fully tested, audited for public safety (no real names, IDs or personal
  details in anything tracked), and published before the next begins.
- New ideas go to the roadmap's "later" row; they don't grow the current release.

## Roadmap

| Version | Goal |
|---|---|
| **0.1.0** | `now` and `zone` for IANA names, regional labels and a curated set of abbreviations; installable from GitHub with optional tab completion on macOS, Windows, Linux |
| 0.2.0 | `convert`, with 12/24-hour, `noon`, `midnight` input |
| 0.3.0 | Built-in major-city table in the resolver |
| 0.4.0 | `overlap`, date-aware |
| 0.5.0 | `config`: home zone override, working hours, 12/24h |
| 0.6.0 | `contact` and `place` |
| later | Reverse lookup (F3), 24-hour by region (F8), GeoNames city data, online lookup, aliases, `--json`, overlap for 3+ people |

### 0.1.0 build stages

Each stage is implemented, tested, reviewed, fixed and committed before the next.

| Stage | Scope | Status |
|---|---|---|
| 1 | Package skeleton (`pyproject.toml`, MIT license, `src/` layout), core/CLI split, resolver for IANA identifiers + this computer's zone, `now`, `--help`, `--version`, tests | done |
| 2 | Curated label/abbreviation table (see "Supported labels and abbreviations"); ambiguity errors (`CST`, `IST`); out-of-season warnings; other-meaning notes (`PST`, `CDT`); `now` accepts all of it; table checked against the tz database by tests | done |
| 3 | `zone` command, including the next clock change | done |
| 4 | GitHub Actions on macOS/Windows/Linux (install + CLI run + tests), tab-completion instructions, README install steps, first-run test, public-safety audit, release | done except first-run test and publication |

### 0.1.0 acceptance criteria

1. `timebridge now [ZONE]` prints the current time (12- and 24-hour), date, abbreviation
   (if one exists) and UTC offset; no argument = this computer's zone.
2. `timebridge zone ZONE` prints the IANA identifier, friendly regional name where one
   reliably exists, regional label, current abbreviation, UTC offset and DST status.
3. The resolver accepts IANA identifiers (any case) and the curated labels and
   abbreviations, documented in a table. Ambiguous abbreviations (`CST`, `IST`) explain
   the meanings and list supported inputs, exit code 2. A specific abbreviation used out
   of season is answered literally, with a warning and the DST-aware alternative.
4. `-h`/`--help` and `--version` work. Every expected error is a short message on stderr, no
   traceback.
5. Tab completion is optional and documented (`--install-completion`).
6. CI on macOS, Windows and Linux installs the package, runs the `timebridge` command,
   and passes the tests, on Python 3.12 and the newest release.
7. README install steps (pipx from GitHub) pass the maintainer's first-run test on macOS.
8. Public-safety audit passes: no real people, IDs or personal details in tracked files.
9. Tagged `v0.1.0` and published as a GitHub release.
