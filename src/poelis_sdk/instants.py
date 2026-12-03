"""Format timezone-aware datetimes as UTC instants."""

from __future__ import annotations

from datetime import datetime, timezone


def format_instant(value: datetime) -> str:
    """Format an aware datetime as UTC ISO-8601 with a ``Z`` suffix.

    The value is converted to UTC. A non-zero microsecond is preserved,
    matching :meth:`datetime.datetime.isoformat`.

    Args:
        value: Timezone-aware datetime.

    Returns:
        UTC timestamp such as ``2026-12-03T23:22:00Z``.

    Raises:
        TypeError: If ``value`` is not a datetime, or is naive.
    """

    if not isinstance(value, datetime):
        raise TypeError(f"format_instant() expected datetime, got {type(value).__name__}")
    if value.tzinfo is None or value.utcoffset() is None:
        raise TypeError("format_instant() requires an aware datetime")
    rendered = value.astimezone(timezone.utc).isoformat()
    if rendered.endswith("+00:00"):
        return f"{rendered[:-6]}Z"
    return rendered
