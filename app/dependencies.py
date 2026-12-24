from typing import cast

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


def get_session_factory(request: Request) -> async_sessionmaker[AsyncSession]:
    return cast(async_sessionmaker[AsyncSession], request.app.state.session_factory)


def get_client_address(request: Request) -> str:
    peer = request.client.host if request.client else ""
    return request.headers.get("x-real-ip", peer)
