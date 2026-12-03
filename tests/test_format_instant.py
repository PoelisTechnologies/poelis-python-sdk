"""Tests for the public format_instant helper."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone, tzinfo

import pytest

import poelis_sdk
from poelis_sdk import format_instant


def test_format_instant_is_public() -> None:
    assert poelis_sdk.format_instant is format_instant
    assert "format_instant" in poelis_sdk.__all__


def test_utc_datetime_uses_z_suffix() -> None:
    value = datetime(2026, 11, 17, 9, 30, 45, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-11-17T09:30:45Z"


def test_zero_offset_uses_z_suffix() -> None:
    value = datetime(2026, 11, 17, 9, 30, tzinfo=timezone(timedelta(0)))
    assert format_instant(value) == "2026-11-17T09:30:00Z"


def test_positive_offset_converts_to_utc() -> None:
    value = datetime(2026, 11, 17, 11, 30, tzinfo=timezone(timedelta(hours=2)))
    assert format_instant(value) == "2026-11-17T09:30:00Z"


def test_negative_offset_converts_to_utc() -> None:
    value = datetime(2026, 1, 1, 1, 15, tzinfo=timezone(timedelta(hours=-5)))
    assert format_instant(value) == "2026-01-01T06:15:00Z"


def test_positive_offset_converts_across_midnight() -> None:
    value = datetime(2026, 1, 1, 1, 15, tzinfo=timezone(timedelta(hours=5)))
    assert format_instant(value) == "2025-12-31T20:15:00Z"


def test_microseconds_are_preserved() -> None:
    value = datetime(2026, 11, 17, 9, 30, 0, 123456, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-11-17T09:30:00.123456Z"


def test_naive_datetime_raises_type_error() -> None:
    with pytest.raises(TypeError, match="aware"):
        format_instant(datetime(2026, 11, 17, 9, 30))


def test_tzinfo_with_no_offset_raises_type_error() -> None:
    class NoOffset(tzinfo):
        def utcoffset(self, dt: datetime | None) -> None:
            return None

    value = datetime(2026, 11, 17, 9, 30, tzinfo=NoOffset())
    with pytest.raises(TypeError, match="aware"):
        format_instant(value)


def test_non_datetime_raises_type_error() -> None:
    with pytest.raises(TypeError, match="datetime"):
        format_instant("2026-11-17T09:30:00Z")  # type: ignore[arg-type]
