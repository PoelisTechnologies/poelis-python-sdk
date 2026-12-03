"""Unit tests for public UTC instant formatting."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone, tzinfo
from typing import Any

import pytest

from poelis_sdk import format_instant


def test_format_instant_utc_omits_zero_fraction() -> None:
    value = datetime(2026, 11, 17, 9, 30, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-11-17T09:30:00Z"


def test_format_instant_keeps_microseconds() -> None:
    value = datetime(2026, 11, 17, 9, 30, 0, 123456, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-11-17T09:30:00.123456Z"


def test_format_instant_converts_positive_offset_to_utc() -> None:
    value = datetime(2026, 11, 17, 11, 30, tzinfo=timezone(timedelta(hours=2)))
    assert format_instant(value) == "2026-11-17T09:30:00Z"


def test_format_instant_converts_negative_offset_across_midnight() -> None:
    value = datetime(2026, 11, 17, 20, 15, 30, tzinfo=timezone(timedelta(hours=-5)))
    assert format_instant(value) == "2026-11-18T01:15:30Z"


def test_format_instant_converts_minute_offset() -> None:
    value = datetime(2026, 11, 17, 15, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    assert format_instant(value) == "2026-11-17T09:30:00Z"


def test_format_instant_rejects_naive_datetime() -> None:
    with pytest.raises(TypeError, match="aware"):
        format_instant(datetime(2026, 11, 17, 9, 30))


def test_format_instant_rejects_tzinfo_with_no_offset() -> None:
    class _NoOffset(tzinfo):
        def utcoffset(self, dt: datetime | None) -> None:
            return None

    with pytest.raises(TypeError, match="aware"):
        format_instant(datetime(2026, 11, 17, 9, 30, tzinfo=_NoOffset()))


def test_format_instant_rejects_non_datetime() -> None:
    value: Any = "2026-11-17T09:30:00Z"
    with pytest.raises(TypeError, match="datetime"):
        format_instant(value)
