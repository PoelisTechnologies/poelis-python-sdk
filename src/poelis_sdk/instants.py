"""Format timezone-aware datetimes as UTC instants."""

from __future__ import annotations

from datetime import datetime, timezone


def format_instant(value: datetime) -> str:
    """Format an aware datetime as UTC ISO-8601 with a ``Z`` suffix.

    The value is converted to UTC. Fractional seconds are included only when
    the microsecond component is non-zero, matching ``datetime.isoformat``.

    Args:
        value: Timezone-aware datetime.

    Returns:
        UTC timestamp, for example ``2026-11-17T09:30:00Z``.

    Raises:
        TypeError: If ``value`` is not a datetime, or is naive.
    """

    if not isinstance(value, datetime):
        raise TypeError("format_instant() requires a datetime")
    # Aware means tzinfo is set and utcoffset() returns a timedelta.
    if value.utcoffset() is None:
        raise TypeError("format_instant() requires an aware datetime")
    formatted = value.astimezone(timezone.utc).isoformat()
    return formatted.removesuffix("+00:00") + "Z"
