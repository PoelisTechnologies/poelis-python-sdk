"""Unit tests for format_instant. No network or credentials."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone, tzinfo

import pytest

from poelis_sdk import format_instant


class _Offsetless(tzinfo):
    """tzinfo that reports no offset, which datetime treats as naive."""

    def utcoffset(self, dt: datetime | None) -> None:
        return None

    def dst(self, dt: datetime | None) -> None:
        return None

    def tzname(self, dt: datetime | None) -> None:
        return None


def test_utc_datetime_uses_z_suffix() -> None:
    value = datetime(2026, 12, 3, 23, 22, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-12-03T23:22:00Z"


def test_non_utc_offset_converts_before_formatting() -> None:
    value = datetime(2026, 12, 4, 1, 30, tzinfo=timezone(timedelta(hours=2)))
    assert format_instant(value) == "2026-12-03T23:30:00Z"
    assert value == datetime(2026, 12, 4, 1, 30, tzinfo=timezone(timedelta(hours=2)))


def test_negative_offset_and_microseconds_are_preserved() -> None:
    value = datetime(2026, 5, 1, 10, 0, 0, 5, tzinfo=timezone(timedelta(hours=-4)))
    assert format_instant(value) == "2026-05-01T14:00:00.000005Z"


def test_zero_offset_that_is_not_timezone_utc() -> None:
    value = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone(timedelta(0)))
    assert format_instant(value) == "2026-01-02T03:04:05Z"


def test_naive_datetime_raises_type_error() -> None:
    with pytest.raises(TypeError, match="aware"):
        format_instant(datetime(2026, 12, 3, 23, 22))


def test_tzinfo_without_offset_raises_type_error() -> None:
    with pytest.raises(TypeError, match="aware"):
        format_instant(datetime(2026, 12, 3, 23, 22, tzinfo=_Offsetless()))


def test_non_datetime_raises_type_error() -> None:
    with pytest.raises(TypeError):
        format_instant("2026-12-03T23:22:00Z")  # type: ignore[arg-type]
