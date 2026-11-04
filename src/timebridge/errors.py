"""Errors raised by the core library. The CLI turns these into friendly messages."""

from __future__ import annotations

from timebridge.labels import Meaning


class TimeBridgeError(Exception):
    """Base class for every error the core library raises on purpose."""


class UnknownZoneError(TimeBridgeError):
    """The input didn't match any supported time zone."""

    def __init__(self, text: str, suggestions: list[str]):
        self.text = text
        self.suggestions = suggestions
        message = f"Unknown time zone {text!r}."
        if suggestions:
            message += " Did you mean " + _or_list(suggestions) + "?"
        super().__init__(message)


class AmbiguousZoneError(TimeBridgeError):
    """The input is an abbreviation with several meanings; `meanings` lists them."""

    def __init__(self, abbreviation: str, meanings: list[Meaning]):
        self.abbreviation = abbreviation
        self.meanings = meanings
        super().__init__(f"{abbreviation!r} is ambiguous.")


class LocalZoneError(TimeBridgeError):
    """This computer's time zone couldn't be determined."""


def _or_list(items: list[str]) -> str:
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " or " + items[-1]
