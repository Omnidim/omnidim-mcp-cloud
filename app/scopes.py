from typing import Final

DEFAULT_SCOPE: Final[str] = "omnidim:all"
SUPPORTED_SCOPES: Final[tuple[str, ...]] = (DEFAULT_SCOPE,)
READ_SCOPE: Final[str] = "omnidim:read"


def parse_scope(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [s for s in raw.split() if s]


def unknown_scopes(requested: list[str]) -> list[str]:
    return [s for s in requested if s not in SUPPORTED_SCOPES]


def can_write(scope: str) -> bool:
    return DEFAULT_SCOPE in parse_scope(scope)
