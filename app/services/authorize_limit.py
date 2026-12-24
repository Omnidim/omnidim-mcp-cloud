from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Final

import structlog
from sqlalchemy import case
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import AuthorizeAttempts
from app.security import hash_secret
from app.services.authorize import AuthorizeError

log = structlog.get_logger()

WINDOW: Final = timedelta(minutes=1)
MAX_ATTEMPTS: Final = 60


async def count_attempt(factory: async_sessionmaker[AsyncSession], address: str) -> None:
    now = datetime.now(UTC)
    window_is_over = AuthorizeAttempts.window_started_at <= now - WINDOW
    count = (
        insert(AuthorizeAttempts)
        .values(address_hash=hash_secret(address), window_started_at=now, attempts=1)
        .on_conflict_do_update(
            index_elements=[AuthorizeAttempts.address_hash],
            set_={
                "window_started_at": case(
                    (window_is_over, now), else_=AuthorizeAttempts.window_started_at
                ),
                "attempts": case((window_is_over, 1), else_=AuthorizeAttempts.attempts + 1),
            },
        )
        .returning(AuthorizeAttempts.attempts)
    )
    async with factory() as session:
        attempts = (await session.execute(count)).scalar_one()
        await session.commit()
    if attempts > MAX_ATTEMPTS:
        log.warning("authorize_rate_limited", attempts=attempts)
        raise AuthorizeError(
            "temporarily_unavailable", "too many sign-in attempts, try again in a minute", 429
        )
