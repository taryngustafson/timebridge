# TimeBridge design

Public design notes. **Every name, person and example in this file and every other file
that ships is invented** (Alice, Bob). Cities are well-known public places.

| | |
|---|---|
| Project | TimeBridge |
| GitHub repository | `timebridge` |
| CLI command | `timebridge` |
| Python package | `timebridge` |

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
- **One resolver.** Every command turns user input into a zone through the same code
  path (below), so a new kind of location is added once and works everywhere.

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

### F6 `zone` output

The abbreviation in effect now, its full name, its UTC offset, the DST-aware regional
label (`PT`), and the next change: e.g. `PDT (Pacific Daylight Time), UTC−7. Switches to
PST on Nov 1.` Many zones have no official letter abbreviation (the zone database writes
Dubai as `+04`); show the offset rather than inventing letters.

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
| **0.1.0** | `now` and `zone` for IANA names, regional labels and specific abbreviations; installable with tab completion on macOS, Windows, Linux |
| 0.2.0 | `convert`, with 12/24-hour, `noon`, `midnight` input |
| 0.3.0 | Built-in major-city table in the resolver |
| 0.4.0 | `overlap`, date-aware |
| 0.5.0 | `config`: home zone override, working hours, 12/24h |
| 0.6.0 | `contact` and `place` |
| later | Reverse lookup (F3), 24-hour by region (F8), GeoNames city data, online lookup, aliases, `--json`, overlap for 3+ people |

### 0.1.0 acceptance criteria (draft)

1. `timebridge now <zone>` prints the current time, date, abbreviation and UTC offset.
   `timebridge now` with no argument uses the computer's zone.
2. `timebridge zone <zone>` prints the zone's IANA name, current abbreviation and full
   name, UTC offset, regional label, and the next DST change (or "no DST").
3. The resolver accepts IANA identifiers, regional labels and specific abbreviations
   from a documented table; ambiguous abbreviations produce an explanation plus choices
   and a non-zero exit code; out-of-season abbreviations get the note above.
4. `--help` and `--version` work; unknown input gives a clear message, not a traceback.
5. Tab completion works in zsh and bash on macOS/Linux and in PowerShell on Windows, and
   the README says how to turn it on.
6. Automated tests, including DST-boundary dates, pass on macOS, Windows and Linux in CI.
7. README install steps work from a clean machine (first-run test by the maintainer on
   macOS; CI covers the others).
8. Public-safety audit passes: no real people, IDs or personal details in tracked files.
9. Tagged `v0.1.0` and published as a GitHub release.
