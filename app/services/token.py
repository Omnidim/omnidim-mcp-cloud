from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Final

import structlog
from sqlalchemy import select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import AccessToken, AuthorizationCode, OAuthClient, RefreshToken
from app.schemas.oauth import AuthMethod
from app.scopes import DEFAULT_SCOPE, READ_SCOPE
from app.security import encrypt_secret, hash_secret
from app.services.upstream_keys import revoke_api_keys

log = structlog.get_logger()

REFRESH_TOKEN_TTL: Final = timedelta(days=90)


class TokenError(Exception):
    def __init__(self, code: str, description: str, status_code: int = 400) -> None:
        super().__init__(description)
        self.code = code
        self.description = description
        self.status_code = status_code


@dataclass(frozen=True)
class IssuedOperatorToken:
    access_token: str
    expires_in: int
    scope: str
    grant_id: str


@dataclass(frozen=True)
class IssuedTokens:
    access_token: str
    refresh_token: str
    expires_in: int
    scope: str
    replaced_grants: dict[str, list[int]] = field(default_factory=dict)


def access_token_ttl() -> timedelta:
    return timedelta(seconds=get_settings().access_token_ttl_seconds)


def _generate_token() -> str:
    return secrets.token_urlsafe(48)


def _generate_grant_id() -> str:
    return secrets.token_urlsafe(16)


def _verify_pkce(verifier: str, expected_challenge: str) -> bool:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    computed = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return hmac.compare_digest(computed, expected_challenge)


def _new_access_token(
    *,
    client_id: str,
    odoo_user_id: int,
    odoo_api_key_id: int,
    odoo_api_key_value: str | None,
    grant_id: str,
    scope: str,
    browser_id_hash: str | None = None,
) -> tuple[str, AccessToken]:
    plain = _generate_token()
    row = AccessToken(
        token_hash=hash_secret(plain),
        client_id=client_id,
        odoo_user_id=odoo_user_id,
        odoo_api_key_id=odoo_api_key_id,
        odoo_api_key_value=odoo_api_key_value,
        grant_id=grant_id,
        browser_id_hash=browser_id_hash,
        scope=scope,
        expires_at=datetime.now(UTC) + access_token_ttl(),
    )
    return plain, row


async def _revoke_grant(session: AsyncSession, grant_id: str, now: datetime) -> None:
    key_ids = (await revoke_grants_locally(session, [grant_id], now)).get(grant_id, [])
    await session.commit()
    await revoke_api_keys(key_ids, grant_id=grant_id)


async def lock_grant(session: AsyncSession, grant_id: str) -> None:
    await session.execute(
        text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": f"grant:{grant_id}"}
    )


async def revoke_grants_locally(
    session: AsyncSession, grant_ids: list[str], now: datetime
) -> dict[str, list[int]]:
    for grant_id in sorted(grant_ids):
        await lock_grant(session, grant_id)
    key_ids: dict[str, list[int]] = {}
    for grant_id, key_id in (
        await session.execute(
            select(AccessToken.grant_id, AccessToken.odoo_api_key_id)
            .where(AccessToken.grant_id.in_(grant_ids))
            .distinct()
        )
    ).tuples():
        key_ids.setdefault(grant_id, []).append(key_id)
    await session.execute(
        update(AccessToken).where(AccessToken.grant_id.in_(grant_ids)).values(revoked_at=now)
    )
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.grant_id.in_(grant_ids))
        .where(RefreshToken.consumed_at.is_(None))
        .values(consumed_at=now)
    )
    return key_ids


async def _replace_browser_grants(
    session: AsyncSession,
    *,
    browser_id_hash: str,
    client_name: str,
    keep_grant_id: str,
    now: datetime,
) -> dict[str, list[int]]:
    replaced = list(
        (
            await session.execute(
                select(AccessToken.grant_id)
                .join(OAuthClient, OAuthClient.client_id == AccessToken.client_id)
                .where(AccessToken.browser_id_hash == browser_id_hash)
                .where(OAuthClient.client_name == client_name)
                .where(AccessToken.revoked_at.is_(None))
                .where(AccessToken.grant_id != keep_grant_id)
                .distinct()
            )
        ).scalars()
    )
    for old_grant_id in replaced:
        log.info("grant_replaced", grant_id=old_grant_id, replaced_by=keep_grant_id)
    return await revoke_grants_locally(session, replaced, now) if replaced else {}


async def _authenticate_client(
    session: AsyncSession,
    client_id: str,
    client_secret: str | None,
    *,
    allow_operator: bool = False,
) -> OAuthClient:
    if client_id == get_settings().operator_client_id and not allow_operator:
        raise TokenError("invalid_client", "client not allowed at this endpoint", 401)
    client: OAuthClient | None = (
        await session.execute(select(OAuthClient).where(OAuthClient.client_id == client_id))
    ).scalar_one_or_none()
    if client is None:
        raise TokenError("invalid_client", "unknown client_id", status_code=401)
    if client.token_endpoint_auth_method == AuthMethod.NONE:
        if client_secret is not None:
            raise TokenError("invalid_client", "public client must not present a secret", 401)
        return client
    if client_secret is None:
        raise TokenError("invalid_client", "client authentication required", 401)
    if client.client_secret_hash is None:
        raise TokenError("invalid_client", "client has no secret on file", 401)
    if not hmac.compare_digest(hash_secret(client_secret), client.client_secret_hash):
        raise TokenError("invalid_client", "bad client_secret", 401)
    return client


def _new_refresh_token(
    *, client_id: str, odoo_user_id: int, grant_id: str, scope: str, now: datetime
) -> tuple[str, RefreshToken]:
    plain = _generate_token()
    row = RefreshToken(
        token_hash=hash_secret(plain),
        client_id=client_id,
        odoo_user_id=odoo_user_id,
        grant_id=grant_id,
        scope=scope,
        expires_at=now + REFRESH_TOKEN_TTL,
    )
    return plain, row


async def _lock_and_check_refresh_token(
    session: AsyncSession, client: OAuthClient, refresh_token: str, now: datetime
) -> RefreshToken:
    presented = (
        await session.execute(
            select(RefreshToken).where(RefreshToken.token_hash == hash_secret(refresh_token))
        )
    ).scalar_one_or_none()
    if presented is None or presented.client_id != client.client_id:
        raise TokenError("invalid_grant", "refresh token not recognised")
    await lock_grant(session, presented.grant_id)
    await session.refresh(presented)
    if presented.expires_at <= now:
        raise TokenError("invalid_grant", "refresh token expired")
    if presented.consumed_at is not None:
        await _revoke_grant(session, presented.grant_id, now)
        raise TokenError("invalid_grant", "refresh token already used (grant revoked)")
    return presented


async def _latest_access_row(session: AsyncSession, grant_id: str) -> AccessToken:
    access_row: AccessToken | None = (
        await session.execute(
            select(AccessToken)
            .where(AccessToken.grant_id == grant_id)
            .order_by(AccessToken.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if access_row is None:
        raise TokenError("invalid_grant", "grant has no access token on file")
    return access_row


async def exchange_refresh_token(
    session: AsyncSession,
    *,
    client_id: str,
    client_secret: str | None,
    refresh_token: str,
) -> IssuedTokens:
    client = await _authenticate_client(session, client_id, client_secret)
    now = datetime.now(UTC)
    presented = await _lock_and_check_refresh_token(session, client, refresh_token, now)
    access_row = await _latest_access_row(session, presented.grant_id)

    new_access, new_access_row = _new_access_token(
        client_id=client.client_id,
        odoo_user_id=presented.odoo_user_id,
        odoo_api_key_id=access_row.odoo_api_key_id,
        odoo_api_key_value=access_row.odoo_api_key_value,
        grant_id=presented.grant_id,
        scope=presented.scope,
    )
    new_refresh, new_refresh_row = _new_refresh_token(
        client_id=client.client_id,
        odoo_user_id=presented.odoo_user_id,
        grant_id=presented.grant_id,
        scope=presented.scope,
        now=now,
    )
    session.add(new_access_row)
    session.add(new_refresh_row)
    presented.consumed_at = now
    presented.replaced_by_hash = new_refresh_row.token_hash

    log.info(
        "tokens_refreshed",
        client_id=client.client_id,
        odoo_user_id=presented.odoo_user_id,
        grant_id=presented.grant_id,
    )

    return IssuedTokens(
        access_token=new_access,
        refresh_token=new_refresh,
        expires_in=int(access_token_ttl().total_seconds()),
        scope=presented.scope,
    )


async def revoke(
    session: AsyncSession,
    *,
    client_id: str,
    client_secret: str | None,
    token: str,
) -> None:
    client = await _authenticate_client(session, client_id, client_secret, allow_operator=True)
    authenticated_client_id = client.client_id
    now = datetime.now(UTC)
    token_hash = hash_secret(token)

    access = (
        await session.execute(
            select(AccessToken).where(AccessToken.token_hash == token_hash)
        )
    ).scalar_one_or_none()
    if access and access.client_id == authenticated_client_id and access.revoked_at is None:
        grant_id = access.grant_id
        await _revoke_grant(session, grant_id, now)
        log.info("token_revoked", client_id=authenticated_client_id, grant_id=grant_id)
        return

    refresh = (
        await session.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
    ).scalar_one_or_none()
    if refresh and refresh.client_id == authenticated_client_id:
        grant_id = refresh.grant_id
        await _revoke_grant(session, grant_id, now)
        log.info("token_revoked", client_id=authenticated_client_id, grant_id=grant_id)


async def _usable_code(
    session: AsyncSession,
    client: OAuthClient,
    *,
    code: str,
    redirect_uri: str,
    code_verifier: str,
    now: datetime,
) -> AuthorizationCode:
    auth_code: AuthorizationCode | None = (
        await session.execute(
            select(AuthorizationCode)
            .where(AuthorizationCode.code_hash == hash_secret(code))
            .with_for_update()
        )
    ).scalar_one_or_none()

    if auth_code is None:
        raise TokenError("invalid_grant", "code not found")
    if auth_code.client_id != client.client_id:
        raise TokenError("invalid_grant", "code does not belong to this client")
    if auth_code.consumed_at is not None:
        raise TokenError("invalid_grant", "code already used")
    if auth_code.expires_at <= now:
        raise TokenError("invalid_grant", "code expired")
    if auth_code.redirect_uri != redirect_uri:
        raise TokenError("invalid_grant", "redirect_uri mismatch")
    if not _verify_pkce(code_verifier, auth_code.code_challenge):
        raise TokenError("invalid_grant", "PKCE verifier does not match challenge")
    return auth_code


async def exchange_authorization_code(
    session: AsyncSession,
    *,
    client_id: str,
    client_secret: str | None,
    code: str,
    redirect_uri: str,
    code_verifier: str,
) -> IssuedTokens:
    client = await _authenticate_client(session, client_id, client_secret)
    now = datetime.now(UTC)
    auth_code = await _usable_code(
        session, client, code=code, redirect_uri=redirect_uri, code_verifier=code_verifier, now=now
    )
    auth_code.consumed_at = now

    grant_id = _generate_grant_id()
    access_plain, access_row = _new_access_token(
        client_id=client.client_id,
        odoo_user_id=auth_code.odoo_user_id,
        odoo_api_key_id=auth_code.odoo_api_key_id,
        odoo_api_key_value=auth_code.odoo_api_key_value,
        grant_id=grant_id,
        browser_id_hash=auth_code.browser_id_hash,
        scope=auth_code.scope,
    )
    refresh_plain, refresh_row = _new_refresh_token(
        client_id=client.client_id,
        odoo_user_id=auth_code.odoo_user_id,
        grant_id=grant_id,
        scope=auth_code.scope,
        now=now,
    )
    session.add(access_row)
    session.add(refresh_row)

    log.info(
        "tokens_issued",
        client_id=client.client_id,
        odoo_user_id=auth_code.odoo_user_id,
        grant_id=grant_id,
    )
    replaced_grants: dict[str, list[int]] = {}
    if auth_code.browser_id_hash:
        replaced_grants = await _replace_browser_grants(
            session,
            browser_id_hash=auth_code.browser_id_hash,
            client_name=client.client_name,
            keep_grant_id=grant_id,
            now=now,
        )

    return IssuedTokens(
        access_token=access_plain,
        refresh_token=refresh_plain,
        expires_in=int(access_token_ttl().total_seconds()),
        scope=auth_code.scope,
        replaced_grants=replaced_grants,
    )


async def _ensure_operator_client(session: AsyncSession, client_id: str) -> None:
    await session.execute(
        insert(OAuthClient)
        .values(
            client_id=client_id,
            client_name="Operator",
            redirect_uris=[],
            grant_types=[],
            response_types=[],
            scope=DEFAULT_SCOPE,
            token_endpoint_auth_method=AuthMethod.NONE,
            metadata_json={},
        )
        .on_conflict_do_nothing(index_elements=[OAuthClient.client_id])
    )


async def issue_operator_token(
    session: AsyncSession,
    *,
    odoo_user_id: int,
    odoo_api_key_id: int,
    odoo_api_key_value: str,
    scope: str = DEFAULT_SCOPE,
) -> IssuedOperatorToken:
    if scope not in (DEFAULT_SCOPE, READ_SCOPE):
        raise TokenError("invalid_scope", "scope must be omnidim:all or omnidim:read")
    client_id = get_settings().operator_client_id
    await _ensure_operator_client(session, client_id)

    grant_id = _generate_grant_id()
    access_plain, access_row = _new_access_token(
        client_id=client_id,
        odoo_user_id=odoo_user_id,
        odoo_api_key_id=odoo_api_key_id,
        odoo_api_key_value=encrypt_secret(odoo_api_key_value),
        grant_id=grant_id,
        scope=scope,
    )
    session.add(access_row)
    log.info(
        "operator_token_issued", odoo_user_id=odoo_user_id, grant_id=grant_id, scope=scope
    )
    return IssuedOperatorToken(
        access_token=access_plain,
        expires_in=int(access_token_ttl().total_seconds()),
        scope=scope,
        grant_id=grant_id,
    )
