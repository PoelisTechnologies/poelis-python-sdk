"""Format absolute instants for the public SDK."""

from __future__ import annotations

from datetime import datetime, timezone


def format_instant(value: datetime) -> str:
    """Format an aware datetime as UTC ISO-8601 with a ``Z`` suffix.

    The wall time is converted to UTC before formatting. Fractional seconds
    are included only when the microsecond component is non-zero, matching
    :meth:`datetime.datetime.isoformat`.

    Args:
        value: Timezone-aware datetime identifying an instant.

    Returns:
        UTC timestamp such as ``2026-11-17T09:30:00Z``.

    Raises:
        TypeError: ``value`` is not a :class:`datetime.datetime`, or it is naive.
    """
    if not isinstance(value, datetime):
        raise TypeError(f"format_instant() expected datetime, got {type(value).__name__}")
    if value.utcoffset() is None:
        raise TypeError("format_instant() expected an aware datetime")
    utc = value.astimezone(timezone.utc).replace(tzinfo=None)
    return f"{utc.isoformat()}Z"
