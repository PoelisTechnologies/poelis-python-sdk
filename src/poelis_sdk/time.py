"""Format timezone-aware datetimes as UTC instants."""

from __future__ import annotations

from datetime import datetime, timezone

_UTC_OFFSET_SUFFIX = "+00:00"


def format_instant(value: datetime) -> str:
    """Format an aware datetime as UTC ISO-8601 with a ``Z`` suffix.

    Args:
        value: Timezone-aware datetime. A non-UTC offset is converted to UTC.

    Returns:
        UTC timestamp, for example ``2026-12-03T23:22:00Z``. Fractional seconds
        are included when the datetime has a non-zero microsecond.

    Raises:
        TypeError: If ``value`` is not a datetime, or is naive.
    """

    if not isinstance(value, datetime):
        raise TypeError("format_instant() expected a datetime")
    if value.tzinfo is None or value.tzinfo.utcoffset(value) is None:
        raise TypeError("format_instant() expected an aware datetime")
    formatted = value.astimezone(timezone.utc).isoformat()
    return formatted.removesuffix(_UTC_OFFSET_SUFFIX) + "Z"
