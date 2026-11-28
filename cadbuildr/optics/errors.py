"""Named errors. Every one is a ``ValueError`` so callers that only know
foundation's conventions still catch them; each message says the fix."""

from __future__ import annotations

__all__ = [
    "BeamPathError",
    "OpticsError",
    "OutOfRange",
    "ThreadMismatch",
    "UnknownSize",
]


class OpticsError(ValueError):
    """Base of every cadbuildr-optics error."""


class UnknownSize(OpticsError, KeyError):
    """A catalogue key (size, series, thread, part family) that is not in the table."""

    def __str__(self) -> str:  # KeyError would repr() the message
        return str(self.args[0]) if self.args else ""


class OutOfRange(OpticsError):
    """A number outside the range the real part family covers."""


class ThreadMismatch(OpticsError):
    """Two threads (SM1 / SM05, 8-32 / M4...) that do not screw together."""


class BeamPathError(OpticsError):
    """A beam path that cannot be traced (no elements, a lens without
    surfaces, an element off the axis by more than the aperture)."""


def check_range(value, lo: float, hi: float, what: str, owner: str) -> float:
    """``float(value)`` when ``lo <= value <= hi``, else :class:`OutOfRange`."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise OutOfRange(f"{owner}: {what} must be a number, got {value!r}") from None
    if not (lo - 1e-9 <= v <= hi + 1e-9):
        raise OutOfRange(f"{owner}: {what} {v:g} is outside {lo:g} .. {hi:g}")
    return v


def lookup(table, key, what: str, owner: str):
    """``table[key]`` or :class:`UnknownSize` listing the choices."""
    if key in table:
        return table[key]
    text = str(getattr(key, "value", key))
    if text in table:
        return table[text]
    choices = ", ".join(str(k) for k in table)
    raise UnknownSize(f"{owner}: unknown {what} {key!r}; choose from {choices}")
