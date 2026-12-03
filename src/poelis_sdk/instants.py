"""Format timezone-aware instants as UTC timestamps."""

from __future__ import annotations

from datetime import datetime, timezone


def format_instant(value: datetime) -> str:
    """Format an aware datetime as a UTC ISO-8601 string with a ``Z`` suffix.

    ``value`` is converted to UTC. Fractional seconds are kept when the
    microsecond component is non-zero, matching :meth:`datetime.datetime.isoformat`.

    Args:
        value: Timezone-aware datetime.

    Returns:
        UTC timestamp such as ``2026-11-17T09:30:00Z``.

    Raises:
        TypeError: ``value`` is not a ``datetime``, or it is naive.
    """
    if not isinstance(value, datetime):
        raise TypeError(f"format_instant() expected datetime, got {type(value).__name__}")
    # A datetime is naive when tzinfo is missing or its offset is undefined.
    if value.tzinfo is None or value.utcoffset() is None:
        raise TypeError("format_instant() requires a timezone-aware datetime")
    rendered = value.astimezone(timezone.utc).isoformat()
    return f"{rendered.removesuffix('+00:00')}Z"
