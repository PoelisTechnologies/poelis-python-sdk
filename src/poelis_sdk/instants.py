"""Format timezone-aware instants for Poelis API values."""

from __future__ import annotations

from datetime import datetime, timezone


def format_instant(value: datetime) -> str:
    """Format an aware datetime as UTC ISO-8601 with a ``Z`` suffix.

    The result matches ``datetime.isoformat()`` after conversion to UTC, with
    ``+00:00`` written as ``Z``. Fractional seconds are included only when the
    instant has a non-zero microsecond.

    Args:
        value: Timezone-aware datetime. A naive datetime is rejected.

    Returns:
        UTC timestamp such as ``2026-11-17T09:30:00Z``.

    Raises:
        TypeError: If ``value`` is not a datetime, or is naive.
    """

    if not isinstance(value, datetime):
        raise TypeError(f"format_instant() expected datetime, got {type(value).__name__}")
    if value.tzinfo is None or value.utcoffset() is None:
        raise TypeError("format_instant() requires an aware datetime")
    formatted = value.astimezone(timezone.utc).isoformat()
    if formatted.endswith("+00:00"):
        return f"{formatted[:-6]}Z"
    return formatted
