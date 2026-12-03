"""Unit tests for format_instant."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone, tzinfo

import pytest

import poelis_sdk
from poelis_sdk import format_instant


class _Offsetless(tzinfo):
    """tzinfo that reports no offset, so the datetime stays naive."""

    def utcoffset(self, dt: datetime | None) -> None:
        return None

    def dst(self, dt: datetime | None) -> None:
        return None

    def tzname(self, dt: datetime | None) -> str:
        return "offsetless"


def test_format_instant_is_public() -> None:
    assert poelis_sdk.format_instant is format_instant
    assert "format_instant" in poelis_sdk.__all__


def test_format_instant_utc() -> None:
    value = datetime(2026, 11, 17, 9, 30, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-11-17T09:30:00Z"


def test_format_instant_keeps_fractional_seconds() -> None:
    value = datetime(2026, 11, 17, 9, 30, 0, 123456, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-11-17T09:30:00.123456Z"


def test_format_instant_converts_offset_to_utc() -> None:
    value = datetime(2026, 11, 17, 4, 30, tzinfo=timezone(timedelta(hours=-5)))
    assert format_instant(value) == "2026-11-17T09:30:00Z"


def test_format_instant_converts_across_midnight() -> None:
    value = datetime(2026, 11, 17, 1, 15, tzinfo=timezone(timedelta(hours=3)))
    assert format_instant(value) == "2026-11-16T22:15:00Z"


def test_format_instant_rejects_naive_datetime() -> None:
    with pytest.raises(TypeError, match="aware datetime"):
        format_instant(datetime(2026, 11, 17, 9, 30))


def test_format_instant_rejects_tzinfo_without_offset() -> None:
    value = datetime(2026, 11, 17, 9, 30, tzinfo=_Offsetless())
    with pytest.raises(TypeError, match="aware datetime"):
        format_instant(value)


def test_format_instant_rejects_non_datetime() -> None:
    with pytest.raises(TypeError, match="requires a datetime"):
        format_instant("2026-11-17T09:30:00Z")  # type: ignore[arg-type]
