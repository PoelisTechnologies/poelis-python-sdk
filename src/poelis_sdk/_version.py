from __future__ import annotations

from importlib import metadata


def _resolve_version() -> str:
    try:
        return metadata.version("poelis-sdk")
    except metadata.PackageNotFoundError:
        return "0.0.0-dev"


__version__: str = _resolve_version()
