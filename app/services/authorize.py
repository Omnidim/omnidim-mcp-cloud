from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Final

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import AuthorizationRequest, OAuthClient
from app.scopes import DEFAULT_SCOPE, READ_SCOPE, granted_scope, offered_scopes, parse_scope
from app.security import hash_secret

log = structlog.get_logger()

REQUEST_TTL: Final = timedelta(minutes=10)
PKCE_MIN_LEN: Final = 43
PKCE_MAX_LEN: Final = 128


class AuthorizeError(Exception):
    def __init__(self, code: str, description: str) -> None:
        super().__init__(description)
        self.code = code
        self.description = description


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


async def _registered_client(session: AsyncSession, params: AuthorizeParams) -> OAuthClient:
    client = (
        await session.execute(select(OAuthClient).where(OAuthClient.client_id == params.client_id))
    ).scalar_one_or_none()
    if client is None:
        raise AuthorizeError("invalid_client", "unknown client_id")
    if params.redirect_uri not in client.redirect_uris:
        raise AuthorizeError("invalid_request", "redirect_uri does not match a registered value")
    return client


def _check_code_flow(params: AuthorizeParams) -> None:
    if params.response_type != "code":
        raise AuthorizeError("unsupported_response_type", "only 'code' is supported")
    if params.code_challenge_method != "S256":
        raise AuthorizeError("invalid_request", "code_challenge_method must be 'S256'")
    if not (PKCE_MIN_LEN <= len(params.code_challenge) <= PKCE_MAX_LEN):
        raise AuthorizeError("invalid_request", "code_challenge must be 43-128 characters")


def _registered_default(registered: str | None, offered: list[str]) -> str:
    asked = [s for s in parse_scope(registered) if s in offered]
    return READ_SCOPE if asked and DEFAULT_SCOPE not in asked else DEFAULT_SCOPE


def _requested_scopes(params: AuthorizeParams, registered: str | None) -> list[str]:
    offered = offered_scopes(get_settings().publish_read_scope)
    scopes = parse_scope(params.scope) or [_registered_default(registered, offered)]
    bad = [s for s in scopes if s not in offered]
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
    requested_scopes = _requested_scopes(params, client.scope)

    request_id = _generate_request_id()
    now = datetime.now(UTC)
    row = AuthorizationRequest(
        request_id_hash=hash_secret(request_id),
        client_id=client.client_id,
        redirect_uri=params.redirect_uri,
        scope=granted_scope(requested_scopes),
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
