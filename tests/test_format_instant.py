"""format_instant renders aware datetimes as UTC ISO-8601."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone, tzinfo

import pytest

from poelis_sdk import format_instant


class _Offsetless(tzinfo):
    """A tzinfo that does not supply an offset, so the datetime stays naive."""

    def utcoffset(self, dt: datetime | None) -> None:
        return None

    def dst(self, dt: datetime | None) -> None:
        return None

    def tzname(self, dt: datetime | None) -> None:
        return None


def test_utc_datetime_uses_z_suffix() -> None:
    value = datetime(2026, 11, 17, 9, 30, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-11-17T09:30:00Z"


def test_non_utc_offset_converts_to_utc() -> None:
    value = datetime(2026, 11, 17, 10, 30, 15, tzinfo=timezone(timedelta(hours=1)))
    assert format_instant(value) == "2026-11-17T09:30:15Z"


def test_positive_offset_can_move_the_utc_date() -> None:
    value = datetime(2026, 11, 17, 2, 30, tzinfo=timezone(timedelta(hours=5)))
    assert format_instant(value) == "2026-11-16T21:30:00Z"


def test_microseconds_are_preserved() -> None:
    value = datetime(2026, 11, 17, 9, 30, 1, 250000, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-11-17T09:30:01.250000Z"


def test_naive_datetime_raises_type_error() -> None:
    with pytest.raises(TypeError, match="timezone-aware"):
        format_instant(datetime(2026, 11, 17, 9, 30))


def test_tzinfo_without_offset_raises_type_error() -> None:
    value = datetime(2026, 11, 17, 9, 30, tzinfo=_Offsetless())
    with pytest.raises(TypeError, match="timezone-aware"):
        format_instant(value)


def test_non_datetime_raises_type_error() -> None:
    with pytest.raises(TypeError, match="datetime"):
        format_instant("2026-11-17T09:30:00Z")  # type: ignore[arg-type]
