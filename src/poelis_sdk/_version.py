from __future__ import annotations

from importlib import metadata


def _resolve_version() -> str:
    """Return installed package version or a dev fallback.

    Returns:
        str: Version string from package metadata, or ``"0.0.0-dev"`` when
        metadata is unavailable (e.g., editable installs without built metadata).
    """

    try:
        return metadata.version("poelis-sdk")
    except metadata.PackageNotFoundError:
        return "0.0.0-dev"


__version__: str = _resolve_version()
