from typing import Annotated, NoReturn

from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.dependencies import get_session_factory
from app.schemas.oauth import BEARER
from app.services.token import (
    IssuedTokens,
    TokenError,
    exchange_authorization_code,
    exchange_refresh_token,
    revoke,
)
from app.services.upstream_keys import revoke_api_keys

router = APIRouter(tags=["oauth"])


def _raise(exc: TokenError) -> NoReturn:
    raise HTTPException(
        status_code=exc.status_code,
        detail={"error": exc.code, "error_description": exc.description},
    ) from exc


def _invalid_request(description: str) -> HTTPException:
    return HTTPException(
        status_code=400, detail={"error": "invalid_request", "error_description": description}
    )


async def _authorization_code_grant(
    factory: async_sessionmaker[AsyncSession],
    background: BackgroundTasks,
    *,
    client_id: str | None,
    client_secret: str | None,
    code: str | None,
    redirect_uri: str | None,
    code_verifier: str | None,
) -> IssuedTokens:
    if not (client_id and code and redirect_uri and code_verifier):
        fields = {
            "client_id": client_id,
            "code": code,
            "redirect_uri": redirect_uri,
            "code_verifier": code_verifier,
        }
        missing = [name for name, value in fields.items() if not value]
        raise _invalid_request(f"missing required form fields: {', '.join(missing)}")
    try:
        async with factory() as session:
            tokens = await exchange_authorization_code(
                session,
                client_id=client_id,
                client_secret=client_secret,
                code=code,
                redirect_uri=redirect_uri,
                code_verifier=code_verifier,
            )
            await session.commit()
    except TokenError as exc:
        _raise(exc)
    for old_grant_id, key_ids in tokens.replaced_grants.items():
        background.add_task(revoke_api_keys, key_ids, grant_id=old_grant_id)
    return tokens


async def _refresh_token_grant(
    factory: async_sessionmaker[AsyncSession],
    *,
    client_id: str | None,
    client_secret: str | None,
    refresh_token: str | None,
) -> IssuedTokens:
    if not client_id or not refresh_token:
        raise _invalid_request("refresh_token grant requires client_id + refresh_token")
    try:
        async with factory() as session:
            tokens = await exchange_refresh_token(
                session,
                client_id=client_id,
                client_secret=client_secret,
                refresh_token=refresh_token,
            )
            await session.commit()
    except TokenError as exc:
        _raise(exc)
    return tokens


@router.post("/token")
async def token(
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    background: BackgroundTasks,
    grant_type: Annotated[str, Form()],
    code: Annotated[str | None, Form()] = None,
    redirect_uri: Annotated[str | None, Form()] = None,
    code_verifier: Annotated[str | None, Form()] = None,
    refresh_token: Annotated[str | None, Form()] = None,
    client_id: Annotated[str | None, Form()] = None,
    client_secret: Annotated[str | None, Form()] = None,
) -> dict[str, object]:
    if grant_type == "authorization_code":
        tokens = await _authorization_code_grant(
            factory,
            background,
            client_id=client_id,
            client_secret=client_secret,
            code=code,
            redirect_uri=redirect_uri,
            code_verifier=code_verifier,
        )
    elif grant_type == "refresh_token":
        tokens = await _refresh_token_grant(
            factory, client_id=client_id, client_secret=client_secret, refresh_token=refresh_token
        )
    else:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "unsupported_grant_type",
                "error_description": "supported: authorization_code, refresh_token",
            },
        )
    return {
        "access_token": tokens.access_token,
        "token_type": BEARER,
        "expires_in": tokens.expires_in,
        "refresh_token": tokens.refresh_token,
        "scope": tokens.scope,
    }


@router.post("/revoke")
async def revoke_endpoint(
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    token: Annotated[str, Form()],
    client_id: Annotated[str, Form()],
    client_secret: Annotated[str | None, Form()] = None,
    token_type_hint: Annotated[str | None, Form()] = None,
) -> Response:
    try:
        async with factory() as session:
            await revoke(session, client_id=client_id, client_secret=client_secret, token=token)
            await session.commit()
    except TokenError as exc:
        _raise(exc)
    return Response(status_code=200)
