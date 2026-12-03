"""Format instants for the public SDK."""

from __future__ import annotations

from datetime import datetime, timezone

_UTC_OFFSET_SUFFIX = "+00:00"


def format_instant(value: datetime) -> str:
    """Format an aware datetime as UTC ISO-8601 with a Z suffix.

    Args:
        value: Timezone-aware datetime. Converted to UTC before formatting.

    Returns:
        UTC timestamp with a ``Z`` suffix, for example ``2026-01-01T00:00:00Z``.
        Microseconds are included when the instant has a fractional second.

    Raises:
        TypeError: If ``value`` is a naive datetime.
    """
    if value.utcoffset() is None:
        raise TypeError("format_instant() requires a timezone-aware datetime")

    rendered = value.astimezone(timezone.utc).isoformat()
    if not rendered.endswith(_UTC_OFFSET_SUFFIX):
        raise ValueError(f"expected a UTC offset, got {rendered!r}")
    return f"{rendered[: -len(_UTC_OFFSET_SUFFIX)]}Z"
