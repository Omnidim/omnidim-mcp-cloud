from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from app import __version__
from app.config import get_settings
from app.db import build_engine, build_session_factory
from app.errors import install_oauth_error_handler
from app.logging import configure_logging
from app.middleware import RequestIdMiddleware
from app.routes import (
    authorize,
    health,
    icons,
    internal,
    mcp,
    register,
    telemetry,
    token,
    wellknown,
)
from app.services import dispatcher
from app.tracing import setup_tracing, tracing_endpoint


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.log_level)
    log = structlog.get_logger()

    engine = build_engine(settings)
    app.state.engine = engine
    app.state.session_factory = build_session_factory(engine)
    await dispatcher.start_worker_client()
    log.info("startup", environment=settings.environment)
    try:
        yield
    finally:
        await dispatcher.close_worker_client()
        await engine.dispose()
        log.info("shutdown")


def create_app() -> FastAPI:
    app = FastAPI(
        title="OmniDimension MCP",
        version=__version__,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    app.add_middleware(RequestIdMiddleware)
    install_oauth_error_handler(app)
    app.include_router(health.router)
    app.include_router(icons.router)
    app.include_router(wellknown.router)
    app.include_router(register.router)
    app.include_router(authorize.router)
    app.include_router(internal.router)
    app.include_router(token.router)
    app.include_router(mcp.router)
    app.include_router(telemetry.router)
    if tracing_endpoint():
        setup_tracing(app)
    return app


app = create_app()
