"""Unit tests for public UTC instant formatting."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone, tzinfo

import pytest

from poelis_sdk import format_instant


def test_format_instant_utc_whole_seconds() -> None:
    value = datetime(2026, 11, 17, 9, 30, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-11-17T09:30:00Z"


def test_format_instant_keeps_microseconds() -> None:
    value = datetime(2026, 11, 17, 9, 30, 1, 250000, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-11-17T09:30:01.250000Z"


def test_format_instant_converts_positive_offset_to_utc() -> None:
    value = datetime(2026, 3, 1, 1, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    assert format_instant(value) == "2026-02-28T19:45:00Z"


def test_format_instant_converts_negative_offset_to_utc() -> None:
    value = datetime(2026, 3, 1, 0, 30, 1, 250000, tzinfo=timezone(timedelta(hours=-2)))
    assert format_instant(value) == "2026-03-01T02:30:01.250000Z"


def test_format_instant_accepts_zero_offset_that_is_not_timezone_utc() -> None:
    value = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone(timedelta(0)))
    assert format_instant(value) == "2026-01-02T03:04:05Z"


def test_format_instant_rejects_naive_datetime() -> None:
    with pytest.raises(TypeError, match="timezone-aware"):
        format_instant(datetime(2026, 11, 17, 9, 30))


class _NullOffset(tzinfo):
    def utcoffset(self, dt: datetime | None) -> None:
        return None

    def tzname(self, dt: datetime | None) -> None:
        return None

    def dst(self, dt: datetime | None) -> None:
        return None


def test_format_instant_rejects_tzinfo_with_no_offset() -> None:
    value = datetime(2026, 11, 17, 9, 30, tzinfo=_NullOffset())
    with pytest.raises(TypeError, match="timezone-aware"):
        format_instant(value)


def test_format_instant_rejects_non_datetime() -> None:
    with pytest.raises(TypeError, match="expected a datetime"):
        format_instant("2026-11-17T09:30:00Z")  # type: ignore[arg-type]
