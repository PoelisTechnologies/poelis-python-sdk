"""Unit tests for formatting aware datetimes as UTC instants."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone, tzinfo

import pytest

from poelis_sdk import format_instant
from poelis_sdk.time import format_instant as format_instant_impl


class _Offsetless(tzinfo):
    """Timezone object whose offset is missing, so the datetime stays naive."""

    def utcoffset(self, dt: datetime | None) -> None:
        return None

    def tzname(self, dt: datetime | None) -> None:
        return None

    def dst(self, dt: datetime | None) -> None:
        return None


def test_format_instant_is_public() -> None:
    import poelis_sdk

    assert format_instant is format_instant_impl
    assert "format_instant" in poelis_sdk.__all__


def test_format_utc_datetime_with_z_suffix() -> None:
    value = datetime(2026, 12, 3, 23, 22, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-12-03T23:22:00Z"


def test_format_preserves_fractional_seconds() -> None:
    value = datetime(2026, 12, 3, 23, 22, 1, 5, tzinfo=timezone.utc)
    assert format_instant(value) == "2026-12-03T23:22:01.000005Z"


def test_format_converts_positive_offset_to_utc() -> None:
    value = datetime(2026, 6, 1, 12, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    assert format_instant(value) == "2026-06-01T06:30:00Z"


def test_format_converts_negative_offset_across_midnight() -> None:
    value = datetime(2026, 6, 1, 1, 15, tzinfo=timezone(timedelta(hours=-4)))
    assert format_instant(value) == "2026-06-01T05:15:00Z"


def test_format_naive_datetime_raises_type_error() -> None:
    with pytest.raises(TypeError, match="aware datetime"):
        format_instant(datetime(2026, 6, 1, 12, 0))


def test_format_offsetless_tzinfo_raises_type_error() -> None:
    value = datetime(2026, 6, 1, 12, 0, tzinfo=_Offsetless())
    with pytest.raises(TypeError, match="aware datetime"):
        format_instant(value)


def test_format_non_datetime_raises_type_error() -> None:
    with pytest.raises(TypeError, match="expected a datetime"):
        format_instant("2026-06-01T12:00:00Z")  # type: ignore[arg-type]
