"""Tests for public instant formatting."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone, tzinfo

import pytest

import poelis_sdk
from poelis_sdk import format_instant


class _Offsetless(tzinfo):
    """Timezone info that reports no offset, so the datetime stays naive."""

    def utcoffset(self, dt: datetime | None) -> None:
        return None

    def tzname(self, dt: datetime | None) -> str:
        return "offsetless"

    def dst(self, dt: datetime | None) -> None:
        return None


def test_format_instant_is_public() -> None:
    assert poelis_sdk.format_instant is format_instant
    assert "format_instant" in poelis_sdk.__all__


def test_format_instant_utc_whole_seconds() -> None:
    value = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-01-01T00:00:00Z"


def test_format_instant_preserves_microseconds() -> None:
    value = datetime(2026, 3, 4, 5, 6, 7, 890123, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-03-04T05:06:07.890123Z"


def test_format_instant_converts_positive_offset_to_utc() -> None:
    value = datetime(2026, 6, 15, 12, 30, 45, 1, tzinfo=timezone(timedelta(hours=2)))
    assert format_instant(value) == "2026-06-15T10:30:45.000001Z"


def test_format_instant_converts_negative_offset_across_midnight() -> None:
    value = datetime(2026, 1, 1, 1, 0, 0, tzinfo=timezone(timedelta(hours=-5)))
    assert format_instant(value) == "2026-01-01T06:00:00Z"


def test_format_instant_converts_half_hour_offset_to_utc() -> None:
    value = datetime(2026, 1, 1, 5, 30, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    assert format_instant(value) == "2026-01-01T00:00:00Z"


def test_format_instant_zero_offset_uses_z_suffix() -> None:
    value = datetime(2026, 5, 1, 8, 9, 10, tzinfo=timezone(timedelta(0)))
    assert format_instant(value) == "2026-05-01T08:09:10Z"


def test_format_instant_naive_raises_type_error() -> None:
    with pytest.raises(TypeError, match="timezone-aware"):
        format_instant(datetime(2026, 1, 1, 0, 0, 0))


def test_format_instant_missing_offset_raises_type_error() -> None:
    value = datetime(2026, 1, 1, tzinfo=_Offsetless())
    with pytest.raises(TypeError, match="timezone-aware"):
        format_instant(value)
