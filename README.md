# TimeBridge

A small command-line tool for people who work with others across time zones: convert
times, look up what time it is somewhere, and find the hours when two workdays overlap.

**Status: in development (0.1.0).** Not released yet. See [DESIGN.md](DESIGN.md) for the
planned features, the open interface questions, and the build stages.

## Planned features

- Show the correct current abbreviation (PST or PDT? EST or EDT?).
- Convert a time from one zone to another (`3pm in Tokyo is what time here?`).
- Look up a city: which time zone it's in and what time it is there now.
- Reverse lookup: given a time like `13:00`, which zones are at that time right now.
- Workday overlap: given two zones and working hours, show the shared window in your own
  time, for finding meeting slots.
- Later: a local contacts file and saved places, so you can ask about a person or a
  small town by name.

Planned to work on macOS, Windows and Linux.
