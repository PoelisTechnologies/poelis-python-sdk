"""UTC instant formatting for the public SDK."""

from __future__ import annotations

from datetime import datetime, timezone


def format_instant(value: datetime) -> str:
    """Format an aware datetime as UTC ISO-8601 with a Z suffix.

    The result uses ``datetime.isoformat`` after conversion to UTC, with the
    ``+00:00`` offset replaced by ``Z``. Fractional seconds are included only
    when the microsecond component is non-zero.

    Args:
        value: Timezone-aware datetime. Naive values are rejected.

    Returns:
        UTC timestamp such as ``2026-11-17T09:30:00Z``.

    Raises:
        TypeError: If ``value`` is not a datetime, or if it is naive.
    """
    if not isinstance(value, datetime):
        raise TypeError("format_instant() expected a datetime")
    if value.tzinfo is None or value.tzinfo.utcoffset(value) is None:
        raise TypeError("format_instant() requires a timezone-aware datetime")
    formatted = value.astimezone(timezone.utc).isoformat()
    if not formatted.endswith("+00:00"):
        raise TypeError("format_instant() could not render a UTC offset")
    return f"{formatted[:-6]}Z"
