"""Tests for the public format_instant helper."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone, tzinfo

import pytest

from poelis_sdk import format_instant


def test_format_instant_utc() -> None:
    value = datetime(2026, 11, 17, 9, 30, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-11-17T09:30:00Z"


def test_format_instant_converts_positive_offset_to_utc() -> None:
    value = datetime(2026, 6, 1, 12, 0, tzinfo=timezone(timedelta(hours=2)))
    assert format_instant(value) == "2026-06-01T10:00:00Z"


def test_format_instant_converts_negative_offset_across_midnight() -> None:
    value = datetime(2026, 1, 1, 1, 30, tzinfo=timezone(timedelta(hours=-5)))
    assert format_instant(value) == "2026-01-01T06:30:00Z"


def test_format_instant_keeps_fractional_seconds() -> None:
    value = datetime(2026, 1, 2, 3, 4, 5, 6000, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-01-02T03:04:05.006000Z"


def test_format_instant_naive_raises() -> None:
    with pytest.raises(TypeError, match="timezone-aware"):
        format_instant(datetime(2026, 11, 17, 9, 30))


def test_format_instant_undefined_offset_raises() -> None:
    class _NoOffset(tzinfo):
        def utcoffset(self, dt: datetime | None) -> None:
            return None

        def dst(self, dt: datetime | None) -> None:
            return None

        def tzname(self, dt: datetime | None) -> str:
            return "NONE"

    with pytest.raises(TypeError, match="timezone-aware"):
        format_instant(datetime(2026, 11, 17, 9, 30, tzinfo=_NoOffset()))


def test_format_instant_rejects_non_datetime() -> None:
    with pytest.raises(TypeError, match="expected datetime"):
        format_instant("2026-11-17T09:30:00Z")  # type: ignore[arg-type]


def test_format_instant_is_exported() -> None:
    import poelis_sdk

    assert poelis_sdk.format_instant is format_instant
    assert "format_instant" in poelis_sdk.__all__
