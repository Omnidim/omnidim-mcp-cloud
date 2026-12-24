from typing import Final

DEFAULT_SCOPE: Final[str] = "omnidim:all"
READ_SCOPE: Final[str] = "omnidim:read"
SUPPORTED_SCOPES: Final[tuple[str, ...]] = (DEFAULT_SCOPE, READ_SCOPE)


def parse_scope(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [s for s in raw.split() if s]


def offered_scopes(publish_read: bool) -> list[str]:
    return list(SUPPORTED_SCOPES) if publish_read else [DEFAULT_SCOPE]


def unknown_scopes(requested: list[str]) -> list[str]:
    return [s for s in requested if s not in SUPPORTED_SCOPES]


def can_write(scope: str) -> bool:
    return DEFAULT_SCOPE in parse_scope(scope)


def granted_scope(scopes: list[str]) -> str:
    return DEFAULT_SCOPE if DEFAULT_SCOPE in scopes else READ_SCOPE
