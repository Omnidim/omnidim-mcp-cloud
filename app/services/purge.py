from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from typing import Final

import structlog
from sqlalchemy import TextClause, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import build_engine, build_session_factory
from app.logging import configure_logging
from app.services.token import revoke_grants_locally
from app.services.upstream_keys import revoke_api_keys

GRACE_AFTER_EXPIRY: Final = timedelta(days=1)

_LAPSED_GRANTS = text(
    """
    SELECT a.grant_id, array_agg(DISTINCT a.odoo_api_key_id)
    FROM oauth_access_token a
    GROUP BY a.grant_id
    HAVING bool_or(a.revoked_at IS NULL)
       AND max(a.expires_at) < :cutoff
       AND NOT EXISTS (
           SELECT 1 FROM oauth_refresh_token live
           WHERE live.grant_id = a.grant_id
             AND live.consumed_at IS NULL
             AND live.expires_at > :now
       )
    """
)

_ACCESS_TOKENS_NO_GRANT_NEEDS = text(
    """
    DELETE FROM oauth_access_token a
    USING (
        SELECT token_hash,
               row_number() OVER (
                   PARTITION BY grant_id ORDER BY created_at, token_hash
               ) AS first_rank,
               row_number() OVER (
                   PARTITION BY grant_id ORDER BY created_at DESC, token_hash DESC
               ) AS last_rank,
               EXISTS (
                   SELECT 1 FROM oauth_refresh_token live
                   WHERE live.grant_id = t.grant_id
                     AND live.consumed_at IS NULL
                     AND live.expires_at > :now
               ) AS grant_is_live,
               bool_or(revoked_at IS NULL) OVER (PARTITION BY grant_id) AS grant_unrevoked
        FROM oauth_access_token t
    ) ranked
    WHERE a.token_hash = ranked.token_hash
      AND a.expires_at < :cutoff
      AND NOT (ranked.grant_is_live AND (ranked.first_rank = 1 OR ranked.last_rank = 1))
      AND (ranked.grant_is_live OR NOT ranked.grant_unrevoked)
    """
)

_REFRESH_TOKENS_OF_DEAD_GRANTS = text(
    """
    DELETE FROM oauth_refresh_token r
    WHERE r.expires_at < :cutoff
       OR NOT EXISTS (
           SELECT 1 FROM oauth_refresh_token live
           WHERE live.grant_id = r.grant_id
             AND live.consumed_at IS NULL
             AND live.expires_at > :now
       )
    """
)

_EXPIRED_AUTHORIZATION_REQUESTS = text(
    "DELETE FROM oauth_authorization_request WHERE expires_at < :cutoff"
)

_UNUSED_EXPIRED_CODES = text(
    "DELETE FROM oauth_authorization_code WHERE expires_at < :cutoff AND consumed_at IS NULL"
)

_OLD_AUTHORIZE_ATTEMPTS = text(
    "DELETE FROM oauth_authorize_attempts WHERE window_started_at < :cutoff"
)


@dataclass(frozen=True)
class Purged:
    lapsed_grants_revoked: int
    access_tokens: int
    refresh_tokens: int
    authorization_requests: int
    authorization_codes: int
    authorize_attempts: int


async def _deleted(session: AsyncSession, statement: TextClause, now: datetime) -> int:
    result = await session.execute(
        statement,
        {"now": now, "cutoff": now - GRACE_AFTER_EXPIRY},
    )
    return int(result.rowcount)  # type: ignore[attr-defined]


async def _revoke_lapsed_grants(session: AsyncSession, now: datetime) -> int:
    lapsed = list(
        (
            await session.execute(_LAPSED_GRANTS, {"now": now, "cutoff": now - GRACE_AFTER_EXPIRY})
        ).tuples()
    )
    await session.commit()
    revoked = 0
    for grant_id, key_ids in lapsed:
        if not await revoke_api_keys(key_ids, grant_id=grant_id):
            continue
        await revoke_grants_locally(session, [grant_id], now)
        await session.commit()
        revoked += 1
    return revoked


async def purge_expired(session: AsyncSession, now: datetime) -> Purged:
    lapsed_grants_revoked = await _revoke_lapsed_grants(session, now)
    purged = Purged(
        lapsed_grants_revoked=lapsed_grants_revoked,
        access_tokens=await _deleted(session, _ACCESS_TOKENS_NO_GRANT_NEEDS, now),
        refresh_tokens=await _deleted(session, _REFRESH_TOKENS_OF_DEAD_GRANTS, now),
        authorization_requests=await _deleted(session, _EXPIRED_AUTHORIZATION_REQUESTS, now),
        authorization_codes=await _deleted(session, _UNUSED_EXPIRED_CODES, now),
        authorize_attempts=await _deleted(session, _OLD_AUTHORIZE_ATTEMPTS, now),
    )
    await session.commit()
    return purged


async def _main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    engine = build_engine(settings)
    try:
        async with build_session_factory(engine)() as session:
            purged = await purge_expired(session, datetime.now(UTC))
        structlog.get_logger().info("purge_expired", **asdict(purged))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(_main())
