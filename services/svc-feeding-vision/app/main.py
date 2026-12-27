"""FastAPI application entry point for svc-feeding-vision."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp

from .api.health import router as health_router
from .core.config import Settings
from .core.correlation import CorrelationIdMiddleware, get_correlation_id
from .core.database import DatabaseManager
from .core.logging import configure_logging
from .core.security import (
    AuthEnforcementMiddleware,
    JwtVerifier,
    PondOwnershipVerifier,
    UserRole,
    normalize_http_error,
)

_logger = logging.getLogger(__name__)


def create_fastapi_app() -> FastAPI:
    """Build and configure the inner FastAPI application for svc-feeding-vision."""
    settings = Settings.from_env()
    configure_logging(settings.service_name, settings.log_level)
    db_manager = DatabaseManager(settings)
    jwt_verifier = JwtVerifier(settings)
    pond_ownership_verifier = PondOwnershipVerifier(settings.pond_config_base_url)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.settings = settings
        application.state.db_manager = db_manager
        application.state.jwt_verifier = jwt_verifier
        application.state.pond_ownership_verifier = pond_ownership_verifier
        await db_manager.connect_initial()
        try:
            yield
        finally:
            await db_manager.close()

    application = FastAPI(
        title="AquaCare Feeding Vision Service",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )

    @application.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=normalize_http_error(exc.status_code, exc.detail),
            headers=exc.headers,
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        _logger.exception(
            "Unhandled exception during HTTP %s %s",
            request.method,
            request.url.path,
            exc_info=exc,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "code": "INTERNAL_ERROR",
                "message": "Internal server error",
                "correlationId": get_correlation_id(),
            },
        )

    application.add_middleware(
        AuthEnforcementMiddleware,
        jwt_verifier=jwt_verifier,
        pond_ownership_verifier=pond_ownership_verifier,
        allowed_roles=(UserRole.CUSTOMER,),
        enforce_pond_ownership=True,
    )
    application.include_router(health_router)
    return application


def create_app() -> ASGIApp:
    """Wrap FastAPI with CorrelationIdMiddleware at the outermost ASGI layer."""
    return CorrelationIdMiddleware(create_fastapi_app())


app: ASGIApp = create_app()
