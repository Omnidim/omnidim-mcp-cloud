from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings, get_settings
from app.dependencies import get_client_address, get_session_factory
from app.services.authorize import (
    AuthorizeError,
    AuthorizeParams,
    begin_authorization,
    is_url_client,
)
from app.services.authorize_limit import WINDOW, count_attempt
from app.services.client_metadata import refresh_url_client

router = APIRouter(tags=["oauth"])


@router.get("/authorize", response_model=None)
async def authorize(
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    settings: Annotated[Settings, Depends(get_settings)],
    address: Annotated[str, Depends(get_client_address)],
    client_id: Annotated[str, Query()],
    redirect_uri: Annotated[str, Query()],
    response_type: Annotated[str, Query()],
    code_challenge: Annotated[str, Query()],
    code_challenge_method: Annotated[str, Query()],
    scope: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
    resource: Annotated[str | None, Query()] = None,
) -> RedirectResponse | JSONResponse:
    params = AuthorizeParams(
        client_id=client_id,
        redirect_uri=redirect_uri,
        response_type=response_type,
        scope=scope or "",
        state=state,
        code_challenge=code_challenge,
        code_challenge_method=code_challenge_method,
        resource=resource,
    )

    try:
        await count_attempt(factory, address)
        if is_url_client(client_id):
            await refresh_url_client(factory, client_id)
        async with factory() as session:
            issued = await begin_authorization(
                session, params, dashboard_base_url=settings.dashboard_base_url
            )
            await session.commit()
    except AuthorizeError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.code, "error_description": exc.description},
            headers=(
                None
                if exc.status_code == status.HTTP_400_BAD_REQUEST
                else {"Retry-After": str(int(WINDOW.total_seconds()))}
            ),
        )

    return RedirectResponse(issued.consent_url, status_code=status.HTTP_302_FOUND)
