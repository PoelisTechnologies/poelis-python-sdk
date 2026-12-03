"""Format timezone-aware instants as UTC ISO-8601."""

from __future__ import annotations

from datetime import datetime, timezone


def format_instant(value: datetime) -> str:
    """Format an aware datetime as UTC ISO-8601 with a ``Z`` suffix.

    Args:
        value: Timezone-aware datetime. A naive datetime is rejected.

    Returns:
        UTC timestamp such as ``2026-11-17T09:30:00Z``. Fractional seconds are
        included only when the instant has a non-zero microsecond.

    Raises:
        TypeError: ``value`` is not a ``datetime``, or it is naive.
    """
    if not isinstance(value, datetime):
        raise TypeError("format_instant() expected a datetime")
    if value.utcoffset() is None:
        raise TypeError("format_instant() expected a timezone-aware datetime")
    utc = value.astimezone(timezone.utc).replace(tzinfo=None)
    return f"{utc.isoformat()}Z"
