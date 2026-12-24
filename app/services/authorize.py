from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Final

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuthorizationRequest, OAuthClient
from app.scopes import DEFAULT_SCOPE, parse_scope, unknown_scopes
from app.security import hash_secret

log = structlog.get_logger()

REQUEST_TTL: Final = timedelta(minutes=10)
PKCE_MIN_LEN: Final = 43
PKCE_MAX_LEN: Final = 128
_LOOPBACK_PORT: Final = re.compile(
    r"^(http://(?:localhost|127\.0\.0\.1|\[::1\])):[0-9]{1,5}(?=[/?]|\Z)"
)


class AuthorizeError(Exception):
    def __init__(self, code: str, description: str, status_code: int = 400) -> None:
        super().__init__(description)
        self.code = code
        self.description = description
        self.status_code = status_code


@dataclass(frozen=True)
class AuthorizeParams:
    client_id: str
    redirect_uri: str
    response_type: str
    scope: str
    state: str | None
    code_challenge: str
    code_challenge_method: str
    resource: str | None


@dataclass(frozen=True)
class IssuedRequest:
    request_id: str
    consent_url: str


def _generate_request_id() -> str:
    return secrets.token_urlsafe(32)


def is_url_client(client_id: str) -> bool:
    return "://" in client_id


def _without_loopback_port(uri: str) -> str:
    return _LOOPBACK_PORT.sub(r"\1", uri)


def _is_registered_redirect(client: OAuthClient, redirect_uri: str) -> bool:
    if redirect_uri in client.redirect_uris:
        return True
    return is_url_client(client.client_id) and _without_loopback_port(redirect_uri) in map(
        _without_loopback_port, client.redirect_uris
    )


async def _registered_client(session: AsyncSession, params: AuthorizeParams) -> OAuthClient:
    client = (
        await session.execute(select(OAuthClient).where(OAuthClient.client_id == params.client_id))
    ).scalar_one_or_none()
    if client is None:
        raise AuthorizeError("invalid_client", "unknown client_id")
    if not _is_registered_redirect(client, params.redirect_uri):
        raise AuthorizeError("invalid_request", "redirect_uri does not match a registered value")
    return client


def _check_code_flow(params: AuthorizeParams) -> None:
    if params.response_type != "code":
        raise AuthorizeError("unsupported_response_type", "only 'code' is supported")
    if params.code_challenge_method != "S256":
        raise AuthorizeError("invalid_request", "code_challenge_method must be 'S256'")
    if not (PKCE_MIN_LEN <= len(params.code_challenge) <= PKCE_MAX_LEN):
        raise AuthorizeError("invalid_request", "code_challenge must be 43-128 characters")


def _requested_scopes(params: AuthorizeParams) -> list[str]:
    scopes = parse_scope(params.scope) or [DEFAULT_SCOPE]
    bad = unknown_scopes(scopes)
    if bad:
        raise AuthorizeError("invalid_scope", f"unknown scope: {bad[0]}")
    return scopes


async def begin_authorization(
    session: AsyncSession,
    params: AuthorizeParams,
    *,
    dashboard_base_url: str,
) -> IssuedRequest:
    client = await _registered_client(session, params)
    _check_code_flow(params)
    requested_scopes = _requested_scopes(params)

    request_id = _generate_request_id()
    now = datetime.now(UTC)
    row = AuthorizationRequest(
        request_id_hash=hash_secret(request_id),
        client_id=client.client_id,
        redirect_uri=params.redirect_uri,
        scope=" ".join(requested_scopes),
        state=params.state,
        code_challenge=params.code_challenge,
        code_challenge_method=params.code_challenge_method,
        resource=params.resource,
        expires_at=now + REQUEST_TTL,
    )
    session.add(row)
    log.info(
        "authorization_request_created",
        client_id=client.client_id,
        scopes=requested_scopes,
        has_state=params.state is not None,
        has_resource=params.resource is not None,
    )

    consent_url = f"{dashboard_base_url.rstrip('/')}/oauth/consent?request_id={request_id}"
    return IssuedRequest(request_id=request_id, consent_url=consent_url)
